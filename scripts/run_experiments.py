"""Run AS13 benchmarks sequentially or verify their saved results"""
import argparse
from collections import Counter
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time

from as13_validation import inspect, require
from experiments import OFFICIAL, ROOT, matrix


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_hash(path):
    with path.open("rb") as stream:
        h = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
        return h.hexdigest()


def git(*args):
    return subprocess.check_output(["git", "-c", f"safe.directory={ROOT}", *args], cwd=ROOT)


def read_if_present(path):
    path = Path(path)
    return path.read_text().strip() if path.is_file() else None


def provenance(binary, root, host_record):
    require(binary.is_file() and os.access(binary, os.X_OK), f"not executable: {binary}")
    untracked = {}
    for name in git("ls-files", "--others", "--exclude-standard", "-z").split(b"\0"):
        if name:
            path = ROOT / os.fsdecode(name)
            if not path.is_relative_to(root):
                untracked[os.fsdecode(name)] = file_hash(path)
    diff = git("diff", "--no-ext-diff", "--binary", "HEAD", "--")
    source = dict(commit=git("rev-parse", "HEAD").decode().strip(),
                  dirty=bool(diff or untracked), diff_sha256=digest(diff), untracked=untracked)
    config = {name: file_hash(ROOT / "scripts" / name)
              for name in ("experiments.py", "as14_selected.py")}
    env = dict(kernel=platform.release(), arch=platform.machine(),
               os_release=read_if_present("/etc/os-release"), cpu_count=os.cpu_count())
    cpuinfo = read_if_present("/proc/cpuinfo") or ""
    env["cpu"] = sorted({line for line in cpuinfo.splitlines()
                         if line.startswith(("model name", "CPU part", "CPU implementer", "Hardware"))})
    mem = read_if_present("/proc/meminfo") or ""
    env["memory"] = next((line for line in mem.splitlines() if line.startswith("MemTotal:")), None)
    env["cgroup"] = {key: read_if_present(Path("/sys/fs/cgroup") / key)
                     for key in ("cpu.max", "memory.max", "cpuset.cpus.effective")}
    # Host hardware identity and Docker image ID come from the host running Compose
    if host_record:
        env["host_record"] = json.loads(host_record.read_text())
        require(isinstance(env["host_record"], dict) and env["host_record"], "empty host record")
    elif not Path("/.dockerenv").exists():
        env["hostname"] = socket.gethostname()
    lscpu = shutil.which("lscpu")
    if lscpu:
        cpu = subprocess.check_output([lscpu], text=True, env={**os.environ, "LC_ALL": "C"})
        # CPU frequency can change between two runs on the same machine
        labels = {"Architecture", "CPU(s)", "On-line CPU(s) list", "Model name",
                  "Vendor ID", "Thread(s) per core", "Core(s) per socket", "Socket(s)"}
        env["lscpu"] = {k: v.strip() for line in cpu.splitlines()
                        for k, _, v in [line.partition(":")] if k in labels}
    env["in_docker"] = Path("/.dockerenv").exists()
    build = binary.parent
    flags = read_if_present(build / "CMakeFiles/imp_bench.dir/flags.make")
    cache = read_if_present(build / "CMakeCache.txt") or ""
    env["build"] = [line for line in cache.splitlines()
                    if line.startswith(("CMAKE_BUILD_TYPE:", "CMAKE_CXX_COMPILER:", "CMAKE_CXX_FLAGS_RELEASE:"))]
    for version_file in sorted(build.glob("CMakeFiles/*/CMakeCXXCompiler.cmake")):
        env["compiler"] = [line for line in version_file.read_text().splitlines()
                           if line.startswith(("set(CMAKE_CXX_COMPILER_ID ", "set(CMAKE_CXX_COMPILER_VERSION "))]
    env["compile_flags"] = next((line for line in (flags or "").splitlines()
                                 if line.startswith("CXX_FLAGS =")), None)
    return dict(source=source, binary=str(binary), binary_sha256=file_hash(binary),
                configuration_sha256=config, environment=env, cwd=str(ROOT))


def positive_int(value):
    return type(value) is int and value > 0


def non_empty_text(value):
    return isinstance(value, str) and bool(value.strip())


def validate_host_record(host):
    require(isinstance(host, dict) and host, "official runs require --host-record")
    host_os = host.get("host_os")
    require(host_os in ("Darwin", "Linux"), "official runs require a macOS or Linux host")
    require(host.get("local_socket") is True, "official runs require a local Docker socket")
    require(host.get("docker_rootless") in (None, False),
            "official runs require rootful Docker (rootless Docker is not supported)")
    if host_os == "Darwin":
        require(host.get("docker_os") == "Docker Desktop", "official macOS runs require Docker Desktop")
    machine_id = host.get("machine_id")
    require(isinstance(machine_id, str) and bool(re.fullmatch(r"[0-9a-f]{64}", machine_id)),
            "official --host-record requires a valid SHA-256 machine_id")
    image_id = host.get("image_id")
    require(isinstance(image_id, str) and bool(re.fullmatch(r"sha256:[0-9a-f]{64}", image_id)),
            "official --host-record requires a valid Docker image_id")
    require(positive_int(host.get("docker_cpus")), "official --host-record requires positive integer docker_cpus")
    require(positive_int(host.get("docker_memory_bytes")),
            "official --host-record requires positive integer docker_memory_bytes")
    if host_os == "Darwin":
        for key in ("model", "chip"):
            require(non_empty_text(host.get(key)), f"official --host-record requires non-empty {key}")
        require(positive_int(host.get("ram_bytes")), "official --host-record requires positive integer ram_bytes")


def validate_environment(env, official):
    flags = (env["compile_flags"] or "").split()
    optimizations = [flag for flag in flags if flag.startswith("-O")]
    require("CMAKE_BUILD_TYPE:STRING=Release" in env["build"] and
            optimizations[-1:] == ["-O3"] and "-DNDEBUG" in flags,
            "expected Release -O3 -DNDEBUG build")
    if official:
        validate_host_record(env.get("host_record"))
        require(env["in_docker"] and 'VERSION_ID="22.04"' in (env["os_release"] or ""),
                "official runs require the Ubuntu 22.04 Docker environment")


@contextmanager
def locked(root):
    # The benchmark inherits this lock if it outlives the batch runner
    fd = os.open(root, os.O_RDONLY)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise ValueError(f"another batch owns {root}") from error
        yield fd
    finally:
        os.close(fd)


def check_manifest(root, manifest, verify):
    path = root / "as13_manifest.json"
    require(not path.is_symlink(), f"symlink manifest: {path}")
    if path.exists():
        existing = json.loads(path.read_text())
        require(existing == manifest, f"incompatible manifest/provenance: {path}")
        return
    require(not verify, f"missing manifest: {path}")
    for run in manifest["runs"]:
        require(inspect(root, run) == "missing", f"unowned output without manifest: {run['csv']}")
    with tempfile.NamedTemporaryFile(mode="w", dir=root, delete=False) as stream:
        temp = Path(stream.name)
        try:
            json.dump(manifest, stream, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
            temp.rename(path)
        finally:
            temp.unlink(missing_ok=True)


def log_attempt(root, record):
    with (root / "as13_failures.jsonl").open("a") as stream:
        stream.write(json.dumps(record) + "\n")


def execute(root, run, fd):
    proc = None
    with tempfile.TemporaryFile() as errors:
        try:
            proc = subprocess.Popen(run["argv"], cwd=ROOT, stderr=errors, pass_fds=(fd,))
            code = proc.wait()
            require(code == 0, f"benchmark exit {code}")
            outcome = inspect(root, run)
            require(outcome != "missing", "exit 0 without published outputs")
            return outcome
        except (OSError, ValueError, KeyboardInterrupt) as error:
            if proc is not None and proc.poll() is None:
                proc.send_signal(signal.SIGINT)
                try:
                    proc.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
            errors.seek(0)
            log_attempt(root, dict(csv=run["csv"], argv=run["argv"],
                                   exit_code=proc.returncode if proc is not None else None,
                                   stderr=errors.read().decode(errors="replace"),
                                   published=any((root / run[k]).exists() for k in ("csv", "meta")),
                                   error=f"{type(error).__name__}: {error}"))
            if isinstance(error, KeyboardInterrupt):
                raise
            raise ValueError(f"{run['csv']}: {error}; see {root / 'as13_failures.jsonl'}") from error


def batch(root, runs, verify, fd):
    pending = []
    outcomes = Counter()
    # A failed benchmark can leave a complete CSV/meta pair on disk
    suspect = {}
    journal = root / "as13_failures.jsonl"
    require(not journal.is_symlink(), f"symlink failure journal: {journal}")
    if journal.exists():
        for line in journal.read_text().splitlines():
            attempt = json.loads(line)
            require(isinstance(attempt, dict) and isinstance(attempt.get("csv"), str)
                    and isinstance(attempt.get("published"), bool), f"invalid failure journal: {journal}")
            suspect[attempt["csv"]] = attempt["published"]
    for run in runs:
        status = inspect(root, run)
        if status == "missing":
            pending.append(run)
        else:
            require(not suspect.get(run["csv"]), f"output from a failed attempt: {run['csv']}")
            outcomes[status] += 1
    skipped = sum(outcomes.values())
    print(f"completed={skipped} skipped={skipped} pending={len(pending)} outcomes={dict(outcomes)}",
          flush=True)
    if verify:
        if pending:
            raise ValueError(f"{len(pending)} missing runs; first: {pending[0]['csv']}")
        return
    start = time.monotonic()
    for i, run in enumerate(pending, 1):
        outcome = execute(root, run, fd)
        if suspect.get(run["csv"]):
            log_attempt(root, dict(csv=run["csv"], published=False, recovered=True))
        outcomes[outcome] += 1
        remaining = len(pending) - i
        eta = (time.monotonic() - start) / i * remaining
        print(f"{run['csv']} {outcome} completed={skipped+i} skipped={skipped} "
              f"pending={remaining} eta_s={eta:.0f}", flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--dry-run", action="store_true", help="print the matrix without writing files")
    modes.add_argument("--verify", action="store_true", help="verify completeness and current provenance")
    parser.add_argument("--experiment", choices=("main", "ablation", "all"), default="all")
    parser.add_argument("--pilot", action="store_true", help="use c1_b and seed 0 in a separate root")
    parser.add_argument("--binary", type=Path, default=ROOT / "build-docker/imp_bench")
    parser.add_argument("--output-root", type=Path)
    parser.add_argument("--host-record", type=Path, help="Host/Docker JSON from env_info.sh --host")
    args = parser.parse_args(argv)
    binary = args.binary.resolve()
    default = ROOT / "build-as13-pilot/raw" if args.pilot else OFFICIAL
    root = (args.output_root or default).resolve()
    try:
        require(not ROOT.is_relative_to(root), "output root contains the source tree")
        official = OFFICIAL.resolve()
        if args.pilot or root != official:
            require(not (root.is_relative_to(official) or official.is_relative_to(root)),
                    "custom and pilot roots must be separate from results/raw")
        all_runs = matrix(binary, root, args.pilot)
        runs = [r for r in all_runs if args.experiment == "all" or
                (args.experiment == "main") == (r["experiment"] == "main")]
        budget = sum(r["options"]["max_time_ms"] for r in runs)
        print(f"runs={len(runs)} files={2*len(runs)} nominal_ms={budget}", flush=True)
        if args.dry_run:
            for run in runs:
                print(f"{run['experiment']} dim={run['dim']} options={json.dumps(run['options'])} "
                      f"meta={root / run['meta']} {shlex.join(run['argv'])}")
            return 0
        info = provenance(binary, root, args.host_record)
        if not args.pilot:
            validate_environment(info["environment"], official=True)
        manifest = dict(schema_version=1, mode="pilot" if args.pilot else "full",
                        provenance=info, runs=all_runs)
        if not args.verify:
            root.mkdir(parents=True, exist_ok=True)
        with locked(root) as fd:
            check_manifest(root, manifest, args.verify)
            batch(root, runs, args.verify, fd)
        return 0
    except KeyboardInterrupt:
        print("Interrupted", file=sys.stderr)
        return 130
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"AS13: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
