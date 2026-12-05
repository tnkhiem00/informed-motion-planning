"""Environment records and AS13 handover files"""

import csv
import json
import math
import os
from pathlib import Path
import platform
import plistlib
import re
import subprocess
import sys
import tempfile

from as13_validation import require
from experiments import OFFICIAL
from run_experiments import digest, provenance, read_if_present, validate_environment, validate_host_record


def output(*argv, optional=False):
    try:
        return subprocess.check_output(argv, text=True, stderr=subprocess.PIPE).strip()
    except (FileNotFoundError, subprocess.CalledProcessError) as error:
        if optional:
            return None
        raise ValueError(f"failed to run {' '.join(argv)}: {getattr(error, 'stderr', '') or error}") from error


def first_line(*argv):
    text = output(*argv, optional=True)
    return text.splitlines()[0] if text else None


def linux_machine_id():
    for path in ("/etc/machine-id", "/var/lib/dbus/machine-id"):
        try:
            value = read_if_present(path)
        except OSError:
            continue
        if value and re.fullmatch(r"[0-9a-fA-F]{32}", value) and any(ch != "0" for ch in value):
            return value
    return ""


def docker_endpoint():
    # Match Docker CLI precedence: DOCKER_HOST overrides DOCKER_CONTEXT and the configured context
    host = (os.environ.get("DOCKER_HOST") or "").strip()
    if host:
        return host
    context = (os.environ.get("DOCKER_CONTEXT") or "").strip()
    argv = ["docker", "context", "inspect"]
    if context:
        argv.append(context)
    argv.extend(["--format", "{{.Endpoints.docker.Host}}"])
    return output(*argv)


def is_rootless_security(raw):
    options = json.loads(raw) if raw else []
    return isinstance(options, list) and any(
        isinstance(opt, str) and (opt == "name=rootless" or opt.startswith("name=rootless,"))
        for opt in options)


def host_record(image, official=False):
    system = platform.system()
    # Reject unsupported hosts and remote Docker endpoints before contacting any daemon
    if official:
        require(system in ("Darwin", "Linux"), "official runs require a macOS or Linux host")
    endpoint = docker_endpoint()
    local_socket = endpoint.startswith("unix://") and len(endpoint) > len("unix://")
    if official:
        require(local_socket, "official runs require a local Docker socket")
    record = {"host_os": system, "host_arch": platform.machine()}
    if system == "Darwin":
        def sysctl(key):
            return output("sysctl", "-n", key, optional=True)

        hardware = output("ioreg", "-rd1", "-c", "IOPlatformExpertDevice", optional=True) or ""
        match = re.search(r'"IOPlatformUUID"\s*=\s*"([^"]+)"', hardware)
        machine = match.group(1) if match else ""
        ram = sysctl("hw.memsize")
        physical = sysctl("hw.physicalcpu")
        logical = sysctl("hw.logicalcpu")
        record.update(model=sysctl("hw.model"), chip=sysctl("machdep.cpu.brand_string"),
                      ram_bytes=int(ram) if ram else None,
                      physical_cpus=int(physical) if physical else None,
                      logical_cpus=int(logical) if logical else None,
                      macos=output("sw_vers", "-productVersion", optional=True))
        plist = Path("/Applications/Docker.app/Contents/Info.plist")
        if plist.is_file():
            with plist.open("rb") as stream:
                record["docker_desktop_version"] = plistlib.load(stream).get("CFBundleShortVersionString")
    else:
        machine = linux_machine_id()
        record.update(logical_cpus=os.cpu_count(), host_release=platform.release())
    # Hash the hardware ID locally so the handover contains no serial or hostname
    record["machine_id"] = digest(("as13:" + machine).encode()) if machine else None
    record.setdefault("docker_desktop_version", None)
    engine = output("docker", "info", "--format",
                    "{{.NCPU}}\n{{.MemTotal}}\n{{.OperatingSystem}}\n{{json .SecurityOptions}}")
    cpus, memory, engine_os, security_raw = engine.splitlines()
    if is_rootless_security(security_raw):
        record["docker_rootless"] = True
        if official:
            require(False, "official runs require rootful Docker (rootless Docker is not supported)")
    record.update(docker_cpus=int(cpus), docker_memory_bytes=int(memory), docker_os=engine_os,
                  local_socket=local_socket,
                  docker_version=output("docker", "version", "--format",
                                        "client={{.Client.Version}} server={{.Server.Version}}"),
                  image_id=output("docker", "image", "inspect", image, "--format", "{{.Id}}"))
    if official:
        validate_host_record(record)
    return record


def publish(path, data):
    require(not path.is_symlink(), f"refusing symlink {path}")
    if path.exists():
        require(path.read_bytes() == data, f"existing artifact differs: {path}")
        return
    with tempfile.NamedTemporaryFile(dir=path.parent) as tmp:
        tmp.write(data)
        tmp.flush()
        os.fsync(tmp.fileno())
        os.link(tmp.name, path)


def encoded(record):
    return (json.dumps(record, indent=2, sort_keys=True) + "\n").encode()


def record_environment(binary, destination, mode, host):
    require(mode in ("full", "quick"), "expected quick or full")
    official = OFFICIAL.parent.resolve()
    if mode == "full":
        require(destination == official, "expected the official results directory")
        validate_host_record(host)
    else:
        require(not (destination.is_relative_to(official) or official.is_relative_to(destination)),
                "quick environment records must be outside results")
    raw = destination / "raw"
    require(not raw.is_symlink(), f"refusing symlink {raw}")
    raw.mkdir(parents=True, exist_ok=True)
    host_path = raw / "as13_host.json"
    # Check the fresh host record before accepting artifacts from an earlier container
    with tempfile.NamedTemporaryFile(dir=raw) as tmp:
        tmp.write(encoded(host))
        tmp.flush()
        info = provenance(binary, raw, Path(tmp.name))
    validate_environment(info["environment"], official=(mode == "full"))
    manifest = raw / "as13_manifest.json"
    require(not manifest.is_symlink(), f"refusing symlink {manifest}")
    if manifest.exists():
        require(json.loads(manifest.read_text())["provenance"] == info, "incompatible manifest/provenance")
    env_path = destination / "env.txt"
    if env_path.exists():
        require(not env_path.is_symlink() and json.loads(env_path.read_text())["provenance"] == info,
                f"incompatible environment record: {env_path}")
    publish(host_path, encoded(host))
    if env_path.exists():
        return
    build = binary.parent / "CMakeFiles"
    meminfo = read_if_present("/proc/meminfo") or ""
    packages = output("dpkg-query", "-W", "libompl-dev", "libeigen3-dev", optional=True)
    snapshot = dict(provenance=info, uname=output("uname", "-a", optional=True),
                    uname_m=output("uname", "-m", optional=True),
                    lscpu=output("lscpu", optional=True),
                    mem_available=next((s for s in meminfo.splitlines()
                                        if s.startswith("MemAvailable:")), None),
                    affinity_cpus=sorted(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else None,
                    gcc=first_line("gcc", "--version"),
                    cmake=first_line("cmake", "--version"),
                    python=platform.python_version(), linker=first_line("ld", "--version"),
                    packages=packages.splitlines() if packages else None,
                    bench_link=read_if_present(build / "imp_bench.dir/link.txt"),
                    adapter_flags=read_if_present(build / "imp_ompl_rrtconnect.dir/flags.make"),
                    system_ompl_build_flags=None)
    publish(env_path, encoded(snapshot))


def reference_costs(binary, destination, runs):
    scenes = {r["scene_id"]: r["scene_file"] for r in runs if r["dim"] == 2}
    with tempfile.TemporaryDirectory(dir=destination / "raw") as temp:
        path = Path(temp) / "optimal.csv"
        subprocess.run([binary, *scenes.values(), "--out", path], check=True)
        with path.open(newline="") as stream:
            rows = csv.DictReader(stream)
            require(rows.fieldnames == ["scene_id", "c_star"], "incorrect optimal.csv header")
            ids = []
            for row in rows:
                cost = row["c_star"]
                require(cost == "inf" or (math.isfinite(float(cost)) and float(cost) >= 0),
                        f"invalid reference cost: {row}")
                ids.append(row["scene_id"])
        require(len(ids) == len(scenes) and set(ids) == scenes.keys(), "incorrect reference scene IDs")
        publish(destination / "optimal.csv", path.read_bytes())


def analysis_view(raw, view, manifest):
    # AS11 sees only verified pairs even if it walks results/raw recursively
    require(not any(view.iterdir()), f"expected an empty AS11 input directory: {view}")
    os.link(raw / "as13_manifest.json", view / "as13_manifest.json")
    for run in manifest["runs"]:
        for key in ("csv", "meta"):
            path = Path(run[key])
            require(not path.is_absolute() and ".." not in path.parts, f"invalid manifest path: {path}")
            (view / path.parent).mkdir(parents=True, exist_ok=True)
            os.link(raw / path, view / path)


def main(args):
    action, *params = args
    if action == "host":
        require(len(params) == 1 or (len(params) == 2 and params[1] == "--official"),
                "expected host IMAGE [--official]")
        print(json.dumps(host_record(params[0], official=len(params) == 2), sort_keys=True))
    elif action == "record":
        binary, destination, mode = params
        record_environment(Path(binary).resolve(), Path(destination).resolve(), mode, json.load(sys.stdin))
    elif action == "optimal":
        binary, destination = map(Path, params)
        runs = json.loads((destination / "raw/as13_manifest.json").read_text())["runs"]
        reference_costs(binary, destination, runs)
    elif action == "analysis-view":
        raw, view = map(Path, params)
        manifest = json.loads((raw / "as13_manifest.json").read_text())
        require(manifest["mode"] == "full", "AS11 requires the official manifest")
        analysis_view(raw, view, manifest)
    else:
        raise ValueError(f"unknown workflow step: {action}")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        sys.exit(f"AS13: {error}")
