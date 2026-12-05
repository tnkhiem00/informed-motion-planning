import csv
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import as13_workflow as workflow
from run_experiments import git, validate_environment, validate_host_record

VALID_IMAGE = "sha256:" + "a" * 64
VALID_LINUX_ID = "0123456789abcdef0123456789abcdef"


class EnvironmentTest(unittest.TestCase):
    def setUp(self):
        # Isolate tests from ambient Docker endpoint environment variables
        clean_env = {k: v for k, v in os.environ.items() if k not in ("DOCKER_HOST", "DOCKER_CONTEXT")}
        patcher = patch.dict(os.environ, clean_env, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_host_record_without_personal_identifiers(self):
        def command(*args, optional=False):
            if args[0] == "sysctl":
                return {"hw.memsize": "4096", "hw.model": "model", "machdep.cpu.brand_string": "chip"}.get(args[-1])
            if args[0] == "ioreg":
                return '"IOPlatformUUID" = "private-hardware-id"'
            if args[:2] == ("docker", "info"):
                return '4\n2048\nDocker Desktop\n["name=seccomp,profile=builtin"]'
            if args[:2] == ("docker", "context"):
                return "unix:///socket"
            if args[:3] == ("docker", "image", "inspect"):
                return VALID_IMAGE
            return "client=29.0 server=29.0"

        with patch.object(workflow, "output", command), patch("platform.system", return_value="Darwin"):
            first = workflow.host_record("dev", official=True)
            self.assertEqual(first, workflow.host_record("dev"))
        self.assertNotIn("private-hardware-id", json.dumps(first))
        self.assertNotIn("docker_rootless", first)
        self.assertEqual((first["ram_bytes"], first["docker_cpus"], first["docker_memory_bytes"]), (4096, 4, 2048))
        self.assertIsNone(first["physical_cpus"])
        self.assertIsNone(first["logical_cpus"])
        env = dict(build=["CMAKE_BUILD_TYPE:STRING=Release"], compile_flags="CXX_FLAGS = -O3 -DNDEBUG",
                   in_docker=True, os_release='VERSION_ID="22.04"', host_record=first)
        validate_environment(env, official=True)
        for key in ("model", "chip", "ram_bytes", "machine_id", "docker_cpus", "docker_memory_bytes", "image_id"):
            bad = dict(first, **{key: None})
            with self.assertRaisesRegex(ValueError, "host-record"):
                validate_environment(dict(env, host_record=bad), official=True)
        for overrides in (
            {"docker_cpus": True}, {"docker_cpus": 0}, {"docker_cpus": -2}, {"docker_cpus": "4"},
            {"docker_memory_bytes": True}, {"docker_memory_bytes": 0}, {"ram_bytes": True},
            {"ram_bytes": 0}, {"model": "   "}, {"chip": "\t"}, {"machine_id": "   "},
            {"machine_id": "not-a-sha256"}, {"image_id": "   "}, {"image_id": "imp-dev:latest"},
            {"local_socket": "true"}, {"docker_rootless": "false"},
        ):
            with self.assertRaises(ValueError, msg=str(overrides)):
                validate_host_record(dict(first, **overrides))
        with self.assertRaisesRegex(ValueError, "Docker Desktop"):
            validate_environment(dict(env, host_record=dict(first, docker_os="Colima")), official=True)
        with self.assertRaisesRegex(ValueError, "local Docker socket"):
            validate_environment(dict(env, host_record=dict(first, local_socket=False)), official=True)
        with self.assertRaisesRegex(ValueError, "Ubuntu 22.04"):
            validate_environment(dict(env, os_release='VERSION_ID="24.04"'), official=True)
        with self.assertRaisesRegex(ValueError, "Ubuntu 22.04"):
            validate_environment(dict(env, in_docker=False), official=True)
        env["compile_flags"] += " -O2"
        with self.assertRaisesRegex(ValueError, "Release"):
            validate_environment(env, official=False)

    def test_linux_host_record_and_official_environment(self):
        def command(*args, optional=False):
            if args[:2] == ("docker", "info"):
                return '8\n4096\nUbuntu 22.04.5 LTS\n["name=apparmor","name=seccomp,profile=builtin"]'
            if args[:2] == ("docker", "context"):
                return "unix:///var/run/docker.sock"
            if args[:3] == ("docker", "image", "inspect"):
                return VALID_IMAGE
            return "client=29.0 server=29.0"

        def fake_read(path):
            if str(path) == "/etc/machine-id":
                return VALID_LINUX_ID
            if str(path) == "/proc/meminfo":
                return "MemAvailable: 3000 kB"
            return None

        with patch.object(workflow, "output", command), \
                patch.object(workflow, "read_if_present", side_effect=fake_read), \
                patch("platform.system", return_value="Linux"):
            linux_host = workflow.host_record("dev", official=True)
        self.assertEqual(linux_host["host_os"], "Linux")
        self.assertNotIn(VALID_LINUX_ID, json.dumps(linux_host))
        self.assertNotIn("docker_rootless", linux_host)
        self.assertTrue(linux_host["local_socket"])
        self.assertEqual((linux_host["docker_cpus"], linux_host["docker_memory_bytes"]), (8, 4096))
        for mac_field in ("model", "chip", "ram_bytes"):
            self.assertNotIn(mac_field, linux_host)

        env = dict(build=["CMAKE_BUILD_TYPE:STRING=Release"], compile_flags="CXX_FLAGS = -O3 -DNDEBUG",
                   in_docker=True, os_release='VERSION_ID="22.04"', host_record=linux_host)
        validate_environment(env, official=True)
        validate_environment(dict(env, host_record=dict(linux_host, model=None, chip=None, ram_bytes=None)),
                             official=True)
        for key in ("machine_id", "docker_cpus", "docker_memory_bytes", "image_id"):
            with self.assertRaisesRegex(ValueError, "host-record"):
                validate_environment(dict(env, host_record=dict(linux_host, **{key: None})), official=True)
        with self.assertRaisesRegex(ValueError, "local Docker socket"):
            validate_environment(dict(env, host_record=dict(linux_host, local_socket=False)), official=True)
        with self.assertRaisesRegex(ValueError, "macOS or Linux"):
            validate_environment(dict(env, host_record=dict(linux_host, host_os="Windows")), official=True)

        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp).resolve()
            official = base / "results"
            binary = base / "build/imp_bench"
            binary.parent.mkdir()
            binary.touch()
            linux_info = {"binary_sha256": "abc", "environment": env}
            mem_values = iter(["MemAvailable: 3000 kB", "MemAvailable: 2500 kB"])

            def container_read(path):
                if str(path) == "/proc/meminfo":
                    return next(mem_values)
                return None

            with patch.object(workflow, "OFFICIAL", official / "raw"), \
                    patch.object(workflow, "provenance", return_value=linux_info), \
                    patch.object(workflow, "output", return_value=None), \
                    patch.object(workflow, "read_if_present", side_effect=container_read):
                workflow.record_environment(binary, official, "full", linux_host)
                saved = json.loads((official / "env.txt").read_text())
                self.assertEqual(saved["provenance"], linux_info)
                # Second Linux container resumes cleanly when stable provenance matches
                workflow.record_environment(binary, official, "full", linux_host)
                self.assertEqual(json.loads((official / "env.txt").read_text()), saved)
                # Mac host cannot resume a dataset recorded on Linux
                mac_host = dict(linux_host, host_os="Darwin", docker_os="Docker Desktop",
                                model="Mac", chip="Apple", ram_bytes=8192)
                mac_info = {"binary_sha256": "abc", "environment": dict(env, host_record=mac_host)}
                with patch.object(workflow, "provenance", return_value=mac_info), \
                        self.assertRaisesRegex(ValueError, "incompatible environment record"):
                    workflow.record_environment(binary, official, "full", mac_host)
            mac_official = base / "mac-results"
            with patch.object(workflow, "OFFICIAL", mac_official / "raw"), \
                    patch.object(workflow, "provenance", return_value=mac_info), \
                    patch.object(workflow, "output", return_value=None), \
                    patch.object(workflow, "read_if_present", return_value="MemAvailable: 2000 kB"):
                workflow.record_environment(binary, mac_official, "full", mac_host)
                self.assertEqual(json.loads((mac_official / "env.txt").read_text())["provenance"], mac_info)
                # Linux host cannot resume a dataset recorded on Mac
                with patch.object(workflow, "provenance", return_value=linux_info), \
                        self.assertRaisesRegex(ValueError, "incompatible environment record"):
                    workflow.record_environment(binary, mac_official, "full", linux_host)

    def test_docker_endpoint_precedence_and_early_remote_rejection(self):
        calls = []

        def fake_output(*args, optional=False):
            calls.append(args)
            if args[:2] == ("docker", "context"):
                return "ssh://user@remote" if "remote-ctx" in args else "unix:///var/run/docker.sock"
            raise AssertionError(f"daemon command should not run: {args}")

        with patch.object(workflow, "output", fake_output), patch("platform.system", return_value="Linux"):
            # DOCKER_HOST overrides DOCKER_CONTEXT without calling docker context inspect
            with patch.dict(os.environ, {"DOCKER_HOST": "tcp://1.2.3.4:2375", "DOCKER_CONTEXT": "local-ctx"}):
                self.assertEqual(workflow.docker_endpoint(), "tcp://1.2.3.4:2375")
                self.assertEqual(calls, [])
                with self.assertRaisesRegex(ValueError, "local Docker socket"):
                    workflow.host_record("dev", official=True)
                self.assertEqual(calls, [])

            # DOCKER_CONTEXT is inspected when DOCKER_HOST is unset and rejects remote before docker info
            with patch.dict(os.environ, {"DOCKER_CONTEXT": "remote-ctx"}):
                self.assertEqual(workflow.docker_endpoint(), "ssh://user@remote")
                self.assertEqual(calls[-1], ("docker", "context", "inspect", "remote-ctx",
                                             "--format", "{{.Endpoints.docker.Host}}"))
                with self.assertRaisesRegex(ValueError, "local Docker socket"):
                    workflow.host_record("dev", official=True)
                self.assertTrue(all(call[:2] == ("docker", "context") for call in calls))

            # Configured default context is inspected when both variables are unset
            calls.clear()
            self.assertEqual(workflow.docker_endpoint(), "unix:///var/run/docker.sock")
            self.assertEqual(calls, [("docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}")])

    def test_rootless_docker_is_rejected_for_official_runs(self):
        calls = []

        def command(*args, optional=False):
            calls.append(args)
            if args[:2] == ("docker", "context"):
                return "unix:///run/user/1000/docker.sock"
            if args[:2] == ("docker", "info"):
                return '8\n4096\nUbuntu 22.04.5 LTS\n["name=seccomp,profile=builtin","name=rootless"]'
            if args[:3] == ("docker", "image", "inspect"):
                return VALID_IMAGE
            return "client=29.0 server=29.0"

        with patch.object(workflow, "output", command), \
                patch.object(workflow, "read_if_present", return_value=VALID_LINUX_ID), \
                patch("platform.system", return_value="Linux"):
            with self.assertRaisesRegex(ValueError, "rootless"):
                workflow.host_record("dev", official=True)
            self.assertFalse(any(call[:2] == ("docker", "version") for call in calls))
            non_official = workflow.host_record("dev", official=False)
        self.assertTrue(non_official["docker_rootless"])
        with self.assertRaisesRegex(ValueError, "rootless"):
            validate_host_record(non_official)

    def test_linux_machine_id_validation_and_fallback(self):
        for bad_etc in (None, "", "uninitialized", "0" * 32, "a" * 31, "g" * 32, PermissionError("denied")):
            def reader(path, value=bad_etc):
                if path == "/etc/machine-id":
                    if isinstance(value, Exception):
                        raise value
                    return value
                return VALID_LINUX_ID

            with patch.object(workflow, "read_if_present", side_effect=reader):
                self.assertEqual(workflow.linux_machine_id(), VALID_LINUX_ID)

        for both_bad in ("", "0" * 32, "uninitialized"):
            with patch.object(workflow, "read_if_present", return_value=both_bad):
                self.assertEqual(workflow.linux_machine_id(), "")

        def command(*args, optional=False):
            if args[:2] == ("docker", "context"):
                return "unix:///var/run/docker.sock"
            if args[:2] == ("docker", "info"):
                return '8\n4096\nUbuntu 22.04.5 LTS\n["name=seccomp,profile=builtin"]'
            if args[:3] == ("docker", "image", "inspect"):
                return VALID_IMAGE
            return "client=29.0 server=29.0"

        with patch.object(workflow, "output", command), \
                patch.object(workflow, "read_if_present", return_value="0" * 32), \
                patch("platform.system", return_value="Linux"):
            with self.assertRaisesRegex(ValueError, "machine_id"):
                workflow.host_record("dev", official=True)

    def test_record_environment_resume_and_missing_optional_fields(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp).resolve()
            official = base / "results"
            quick = base / "quick"
            binary = base / "build/imp_bench"
            binary.parent.mkdir()
            binary.touch()
            host = {"host_os": "Darwin", "image_id": "sha256:test"}
            stable_info = {
                "binary_sha256": "abc",
                "environment": dict(build=["CMAKE_BUILD_TYPE:STRING=Release"],
                                    compile_flags="CXX_FLAGS = -O3 -DNDEBUG",
                                    in_docker=True, os_release='VERSION_ID="22.04"',
                                    host_record=host),
            }
            mem_values = iter(["MemAvailable: 2000 kB", "MemAvailable: 1000 kB"])

            def fake_read(path):
                if str(path) == "/proc/meminfo":
                    return next(mem_values)
                return None

            with patch.object(workflow, "OFFICIAL", official / "raw"), \
                    patch.object(workflow, "provenance", return_value=stable_info), \
                    patch.object(workflow, "output", return_value=None), \
                    patch.object(workflow, "read_if_present", side_effect=fake_read):
                workflow.record_environment(binary, quick, "quick", host)
                saved = json.loads((quick / "env.txt").read_text())
                self.assertEqual(saved["provenance"], stable_info)
                self.assertIsNone(saved["lscpu"])
                self.assertIsNone(saved["packages"])
                self.assertIsNone(saved["system_ompl_build_flags"])
                self.assertEqual(saved["mem_available"], "MemAvailable: 2000 kB")
                # Second container has different MemAvailable but identical provenance
                workflow.record_environment(binary, quick, "quick", host)
                self.assertEqual(json.loads((quick / "env.txt").read_text()), saved)
                changed = dict(stable_info, binary_sha256="def")
                with patch.object(workflow, "provenance", return_value=changed), \
                        self.assertRaisesRegex(ValueError, "incompatible environment record"):
                    workflow.record_environment(binary, quick, "quick", host)

    def test_quick_records_cannot_land_in_official_results(self):
        with tempfile.TemporaryDirectory() as temp:
            results = Path(temp).resolve() / "results"
            with patch.object(workflow, "OFFICIAL", results / "raw"):
                for dest in (results, results / "raw/as12"):
                    with self.assertRaisesRegex(ValueError, "outside results"):
                        workflow.record_environment(None, dest, "quick", {})
                with self.assertRaisesRegex(ValueError, "macOS or Linux"):
                    workflow.record_environment(None, results, "full", {"host_os": "Windows", "local_socket": True})
                with self.assertRaisesRegex(ValueError, "local Docker socket"):
                    workflow.record_environment(None, results, "full", {"host_os": "Linux", "local_socket": False})
                with self.assertRaisesRegex(ValueError, "Docker Desktop"):
                    workflow.record_environment(None, results, "full",
                                                {"host_os": "Darwin", "docker_os": "Other", "local_socket": True})
            self.assertFalse(results.exists())

    def test_handover_files_do_not_change_git_provenance(self):
        for path in ("results/env.txt", "results/optimal.csv"):
            self.assertEqual(git("check-ignore", "--no-index", path).decode().strip(), path)

    def test_existing_artifact_preserved(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "env.txt"
            workflow.publish(path, b"original")
            workflow.publish(path, b"original")
            with self.assertRaisesRegex(ValueError, "differs"):
                workflow.publish(path, b"changed")
            self.assertEqual(path.read_bytes(), b"original")


class WorkflowTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name)
        scripts = self.repo / "scripts"
        scripts.mkdir()
        shutil.copy(ROOT / "scripts/reproduce_all.sh", scripts)
        self.script = scripts / "reproduce_all.sh"

    def shell(self, code, *args, stdin=None, extra_env=None):
        env = {k: v for k, v in os.environ.items() if k not in ("DOCKER_HOST", "DOCKER_CONTEXT")}
        if extra_env:
            env.update(extra_env)
        return subprocess.run(["bash", "-ec", f'source "$1"; shift\n{code}', "test", self.script, *args],
                              input=stdin, text=True, capture_output=True, cwd=self.repo, env=env)

    def test_mode_parsing(self):
        for args in [[], ["--raw-only"], ["--quick", "--raw-only"], ["--quick", "--full"],
                     ["--full", "--full"], ["--unknown"]]:
            self.assertEqual(self.shell('parse_mode "$@"', *args).returncode, 2)
        for args in [["--quick"], ["--full"], ["--full", "--raw-only"]]:
            self.assertEqual(self.shell('parse_mode "$@"', *args).returncode, 0)

    def test_analysis_status_and_raw_only(self):
        with (self.repo / "scripts/env_info.sh").open("w") as stream:
            stream.write("echo '{\"image_id\":\"test-image\"}'\n")
        mock_docker = 'docker() { echo "docker $*"; }\n'
        result = self.shell(mock_docker + 'main --full')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("AS11 unavailable", result.stderr)
        self.assertNotIn("docker ", result.stdout)
        result = self.shell(mock_docker + 'main --full --raw-only')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Official raw data complete", result.stdout)
        self.assertNotIn("including AS11", result.stdout)

        # Full modes must pass --official and stop before launching Docker when host preflight fails
        with (self.repo / "scripts/env_info.sh").open("w") as stream:
            stream.write('echo "env_args:$*" >&2; exit 1\n')
        (self.repo / "analysis").mkdir()
        (self.repo / "analysis/run_analysis.py").touch()
        for flags in ("--full --raw-only", "--full"):
            blocked = self.shell(mock_docker + f'main {flags}')
            self.assertNotEqual(blocked.returncode, 0)
            self.assertIn("env_args:--host --official", blocked.stderr)
            self.assertNotIn("docker ", blocked.stdout)

        with (self.repo / "scripts/env_info.sh").open("w") as stream:
            stream.write("echo '{\"image_id\":\"test-image\"}'\n")
        for rc in (0, 9):
            docker = 'docker() { echo "$*"; if [[ "${*: -1}" == analysis/run_analysis.py ]]; then return %d; fi; }\n' % rc
            result = self.shell(docker + 'main --full')
            self.assertEqual(result.returncode, rc, result.stderr)
            self.assertIn("/workspace/results/raw:ro", result.stdout)
            self.assertIn("python3 analysis/run_analysis.py", result.stdout)
            self.assertEqual("including AS11" in result.stdout, rc == 0)

    def test_quick_stage_order_and_fail_fast(self):
        mock = """
cmake() { echo "cmake $*"; }
ctest() { echo "ctest $*"; return "$test_status"; }
bash() { echo "bash $*"; }
python3() { echo "python3 $*"; }
"""
        for rc in (0, 8):
            code = f"test_status={rc}\n" + mock + 'run_workflow quick quickdir build ""'
            result = self.shell(code, stdin="{}\n")
            self.assertEqual(result.returncode, rc, result.stderr)
            lines = result.stdout.splitlines()
            if rc:
                self.assertFalse(any("--experiment" in s or "Validated" in s for s in lines))
                continue
            for i, fragment in enumerate(("cmake -S", "cmake --build", "ctest", "test_tune_as14",
                                          "analysis/tests", "test_run_experiments", "test_as13_workflow",
                                          "env_info.sh", "--experiment main", "--experiment ablation",
                                          "imp_optimal", "--verify", "Validated quick")):
                self.assertIn(fragment, lines[i])
            for i in (8, 9, 11):
                self.assertIn("--pilot", lines[i])
                self.assertIn("--output-root quickdir/raw", lines[i])

    def test_full_raw_only_stage_order(self):
        mock = """
cmake() { echo "cmake $*"; }
ctest() { echo "ctest $*"; }
bash() { echo "bash $*"; }
python3() { echo "python3 $*"; }
"""
        result = self.shell(mock + 'run_workflow full results build-as13-repro ""',
                            stdin='{"host_os":"Linux","local_socket":true}\n')
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = result.stdout.splitlines()
        for i, fragment in enumerate(("cmake -S . -B build-as13-repro", "cmake --build build-as13-repro",
                                      "ctest --test-dir build-as13-repro", "test_tune_as14",
                                      "analysis/tests", "test_run_experiments", "test_as13_workflow",
                                      "env_info.sh --container build-as13-repro/imp_bench results full",
                                      "--experiment main", "--experiment ablation",
                                      "optimal build-as13-repro/imp_optimal results", "--verify",
                                      "Validated full")):
            self.assertIn(fragment, lines[i])
        self.assertFalse(any("--pilot" in s or "analysis-view" in s for s in lines))

    def test_quick_build_and_output_isolation(self):
        with (self.repo / "scripts/env_info.sh").open("w") as stream:
            stream.write("echo '{\"image_id\":\"test-image\"}'\n")
        mock = """
git() { echo "abcdef123456"; }
docker() { echo "docker $*"; }
"""
        result = self.shell(mock + 'main --quick')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("build-as13-quick/abcdef123456/results build-as13-quick/abcdef123456/build", result.stdout)
        self.assertNotIn("build-as13-repro", result.stdout)
        self.assertFalse((self.repo / "build-as13-repro").exists())
        self.assertFalse((self.repo / "results").exists())
        self.assertIn("Quick checks complete", result.stdout)

        target = self.repo / "official-target"
        target.mkdir()
        (self.repo / "build-as13-quick/abcdef123456/results").symlink_to(target)
        blocked = self.shell(mock + 'main --quick')
        self.assertNotEqual(blocked.returncode, 0)
        self.assertIn("symlink", blocked.stderr)

    def test_resume_reuses_existing_build_and_rejects_missing_binary(self):
        raw = self.repo / "quickdir/raw"
        raw.mkdir(parents=True)
        (raw / "as13_manifest.json").write_text("{}")
        result = self.shell('run_workflow quick quickdir build ""', stdin="{}\n")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Missing build for resume", result.stderr)
        self.assertFalse((self.repo / "build").exists())

        build = self.repo / "build"
        build.mkdir()
        for name in ("imp_bench", "imp_optimal"):
            tool = build / name
            tool.write_text("#!/bin/sh\n")
            tool.chmod(0o755)
        mock = """
cmake() { echo "UNEXPECTED_CMAKE"; return 99; }
ctest() { echo "ctest $*"; }
bash() { echo "bash $*"; }
python3() { echo "python3 $*"; }
"""
        resumed = self.shell(mock + 'run_workflow quick quickdir build ""', stdin="{}\n")
        self.assertEqual(resumed.returncode, 0, resumed.stderr)
        self.assertNotIn("UNEXPECTED_CMAKE", resumed.stdout)
        self.assertIn("Reusing build", resumed.stdout)

    def test_only_manifest_files_reach_as11(self):
        raw = self.repo / "raw"
        view = self.repo / "view"
        view.mkdir()
        rows = []
        for group in ("main", "ablation_reference", "as12"):
            folder = raw / group
            folder.mkdir(parents=True)
            row = {}
            for key in ("csv", "meta"):
                row[key] = f"{group}/c1_b_0.{key}"
                (raw / row[key]).write_text(group)
            if group != "as12":
                rows.append(row)
        (raw / "as13_manifest.json").write_text("{}")
        workflow.analysis_view(raw, view, {"runs": rows})
        self.assertEqual({str(p.relative_to(view)) for p in view.rglob("*") if p.is_file()},
                         {"as13_manifest.json"} | {v for row in rows for v in row.values()})

    def test_optimal_uses_two_dimensional_manifest_scenes_once(self):
        (self.repo / "raw").mkdir()
        runs = [{"dim": 2, "scene_id": "a", "scene_file": "a.scene"}] * 2 + [
            {"dim": 4, "scene_id": "b", "scene_file": "b.scene"}]
        def optimal(argv, check):
            self.assertEqual(argv[:-1], ["imp_optimal", "a.scene", "--out"])
            argv[-1].write_text("scene_id,c_star\na,5.5\n")
        with patch.object(subprocess, "run", optimal):
            workflow.reference_costs("imp_optimal", self.repo, runs)
        with (self.repo / "optimal.csv").open() as stream:
            self.assertEqual(list(csv.DictReader(stream)), [{"scene_id": "a", "c_star": "5.5"}])


if __name__ == "__main__":
    unittest.main()
