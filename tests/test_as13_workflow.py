import csv
import json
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
from run_experiments import git, validate_environment


class EnvironmentTest(unittest.TestCase):
    def test_host_record_without_personal_identifiers(self):
        def command(*args, optional=False):
            if args[0] == "sysctl":
                return {"hw.memsize": "4096", "hw.model": "model", "machdep.cpu.brand_string": "chip"}.get(args[-1])
            if args[0] == "ioreg":
                return '"IOPlatformUUID" = "private-hardware-id"'
            if args[:2] == ("docker", "info"):
                return "4\n2048\nDocker Desktop"
            if args[:2] == ("docker", "context"):
                return "unix:///socket"
            return "version-or-image"

        with patch.object(workflow, "output", command), patch("platform.system", return_value="Darwin"):
            first = workflow.host_record("dev")
            self.assertEqual(first, workflow.host_record("dev"))
        self.assertNotIn("private-hardware-id", json.dumps(first))
        self.assertEqual((first["ram_bytes"], first["docker_cpus"], first["docker_memory_bytes"]), (4096, 4, 2048))
        self.assertIsNone(first["physical_cpus"])
        self.assertIsNone(first["logical_cpus"])
        env = dict(build=["CMAKE_BUILD_TYPE:STRING=Release"], compile_flags="CXX_FLAGS = -O3 -DNDEBUG",
                   in_docker=True, os_release='VERSION_ID="22.04"', host_record=first)
        validate_environment(env, official=True)
        first["model"] = None
        with self.assertRaisesRegex(ValueError, "host-record"):
            validate_environment(env, official=True)
        env["compile_flags"] += " -O2"
        with self.assertRaisesRegex(ValueError, "Release"):
            validate_environment(env, official=False)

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
                with self.assertRaisesRegex(ValueError, "benchmark Mac"):
                    workflow.record_environment(None, results, "full", {"host_os": "Linux"})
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

    def shell(self, code, *args, stdin=None):
        return subprocess.run(["bash", "-ec", f'source "$1"; shift\n{code}', "test", self.script, *args],
                              input=stdin, text=True, capture_output=True, cwd=self.repo)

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

        (self.repo / "analysis").mkdir()
        (self.repo / "analysis/run_analysis.py").touch()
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
