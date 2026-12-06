#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

TMP_DIR=""
cleanup() {
    if [[ -n "$TMP_DIR" && -d "$TMP_DIR" ]]; then
        rm -rf -- "$TMP_DIR"
    fi
}
trap cleanup EXIT

usage() {
    cat <<'EOF'
Usage:
  Single run:
    scripts/profile.sh --planner <name> --scene <path> --seed <int> --time-ms <int> --out-dir <dir> [options]

  Suite mode (C1/C2/C3 with informed_rrt_star):
    scripts/profile.sh --suite [--out-dir results/profiling] [--seed 0] [--time-ms 10000] [options]

Options:
  --planner <name>       rrt_star | informed_rrt_star | ompl_rrtconnect
  --scene <path>         Path to .scene file (single-run mode)
  --seed <int>           Non-negative integer seed (default in --suite: 0)
  --time-ms <int>        Positive planning budget in ms (default in --suite: 10000)
  --out-dir <dir>        Output directory (default in --suite: results/profiling)
  --build-dir <dir>      CMake build directory (default: build-profile)
  --binary <path>        Use an existing imp_bench executable (skips CMake build)
  --skip-build           Do not run CMake build step
  --freq <int>           perf sampling frequency Hz (default: $PERF_FREQ or 999)
  --event <name>         perf event or 'auto' (default: $PERF_EVENT or auto)
  --call-graph <mode>    fp | dwarf | lbr (default: $PERF_CALL_GRAPH or fp)
  --eta <float>          Override AS14 eta
  --gamma-factor <float> Override AS14 gamma_factor (RRT* planners only)
  --goal-bias <float>    Override AS14 goal_bias (RRT* planners only)
  --no-rewire            Disable rewiring (RRT* planners only)
  --help                 Show this help message

Environment hooks:
  PERF_BIN               Explicit perf executable path override
  PERF_SEARCH_GLOB       Fallback glob for perf (default: /usr/lib/linux-tools-*/perf)
  PERF_EVENT             Default --event override
  PERF_FREQ              Default --freq override
  PERF_CALL_GRAPH        Default --call-graph override
EOF
}

die() {
    echo "profile.sh: $*" >&2
    exit 1
}

die_usage() {
    echo "profile.sh: $*" >&2
    usage >&2
    exit 2
}

require_opt_val() {
    local flag="$1"
    if [[ $# -lt 2 || -z "${2-}" || "$2" == --* ]]; then
        die_usage "Missing value for $flag"
    fi
}

parse_args() {
    SUITE=false
    PLANNER=""
    SCENE=""
    SEED=""
    TIME_MS=""
    OUT_DIR=""
    BUILD_DIR="build-profile"
    BUILD_DIR_EXPLICIT=false
    BINARY=""
    BINARY_EXPLICIT=false
    SKIP_BUILD=false
    FREQ="${PERF_FREQ:-999}"
    EVENT="${PERF_EVENT:-auto}"
    CALL_GRAPH="${PERF_CALL_GRAPH:-fp}"
    ETA_OVERRIDE=""
    GAMMA_OVERRIDE=""
    GOAL_BIAS_OVERRIDE=""
    NO_REWIRE=false

    if [[ $# -eq 0 ]]; then
        usage >&2
        exit 2
    fi

    while [[ $# -gt 0 ]]; do
        case "$1" in
            --help|-h)
                usage
                exit 0
                ;;
            --suite)
                SUITE=true
                shift
                ;;
            --planner)
                require_opt_val "$1" "${2-}"
                PLANNER="$2"
                shift 2
                ;;
            --scene)
                require_opt_val "$1" "${2-}"
                SCENE="$2"
                shift 2
                ;;
            --seed)
                require_opt_val "$1" "${2-}"
                SEED="$2"
                shift 2
                ;;
            --time-ms)
                require_opt_val "$1" "${2-}"
                TIME_MS="$2"
                shift 2
                ;;
            --out-dir)
                require_opt_val "$1" "${2-}"
                OUT_DIR="$2"
                shift 2
                ;;
            --build-dir)
                require_opt_val "$1" "${2-}"
                BUILD_DIR="$2"
                BUILD_DIR_EXPLICIT=true
                shift 2
                ;;
            --binary)
                require_opt_val "$1" "${2-}"
                BINARY="$2"
                BINARY_EXPLICIT=true
                shift 2
                ;;
            --skip-build)
                SKIP_BUILD=true
                shift
                ;;
            --freq)
                require_opt_val "$1" "${2-}"
                FREQ="$2"
                shift 2
                ;;
            --event)
                require_opt_val "$1" "${2-}"
                EVENT="$2"
                shift 2
                ;;
            --call-graph)
                require_opt_val "$1" "${2-}"
                CALL_GRAPH="$2"
                shift 2
                ;;
            --eta)
                require_opt_val "$1" "${2-}"
                ETA_OVERRIDE="$2"
                shift 2
                ;;
            --gamma-factor)
                require_opt_val "$1" "${2-}"
                GAMMA_OVERRIDE="$2"
                shift 2
                ;;
            --goal-bias)
                require_opt_val "$1" "${2-}"
                GOAL_BIAS_OVERRIDE="$2"
                shift 2
                ;;
            --no-rewire)
                NO_REWIRE=true
                shift
                ;;
            *)
                die_usage "Unknown argument: $1"
                ;;
        esac
    done
}

validate_inputs() {
    if [[ "$BUILD_DIR_EXPLICIT" == false && "$PWD" != "$REPO_ROOT" ]]; then
        BUILD_DIR="$REPO_ROOT/build-profile"
    fi
    if [[ "$SUITE" == true ]]; then
        [[ -z "$SCENE" ]] || die_usage "--scene cannot be combined with --suite"
        : "${PLANNER:=informed_rrt_star}"
        : "${SEED:=0}"
        : "${TIME_MS:=10000}"
        if [[ -z "$OUT_DIR" ]]; then
            if [[ "$PWD" == "$REPO_ROOT" ]]; then
                OUT_DIR="results/profiling"
            else
                OUT_DIR="$REPO_ROOT/results/profiling"
            fi
        fi
    else
        [[ -n "$PLANNER" ]] || die_usage "Missing required argument: --planner"
        [[ -n "$SCENE" ]] || die_usage "Missing required argument: --scene"
        [[ -n "$SEED" ]] || die_usage "Missing required argument: --seed"
        [[ -n "$TIME_MS" ]] || die_usage "Missing required argument: --time-ms"
        [[ -n "$OUT_DIR" ]] || die_usage "Missing required argument: --out-dir"
    fi

    case "$PLANNER" in
        rrt_star|informed_rrt_star|ompl_rrtconnect) ;;
        *) die "Invalid planner '$PLANNER' (expected rrt_star, informed_rrt_star, or ompl_rrtconnect)" ;;
    esac

    if ! [[ "$SEED" =~ ^[0-9]+$ ]]; then
        die "Invalid --seed '$SEED' (expected non-negative integer)"
    fi
    if ! [[ "$TIME_MS" =~ ^[0-9]+$ ]] || [[ "$((10#$TIME_MS))" -le 0 ]]; then
        die "Invalid --time-ms '$TIME_MS' (expected positive integer)"
    fi
    if ! [[ "$FREQ" =~ ^[0-9]+$ ]] || [[ "$((10#$FREQ))" -le 0 ]]; then
        die "Invalid --freq '$FREQ' (expected positive integer)"
    fi
    case "$CALL_GRAPH" in
        fp|dwarf|lbr) ;;
        *) die "Invalid --call-graph '$CALL_GRAPH' (expected fp, dwarf, or lbr)" ;;
    esac
    if [[ -z "$EVENT" || "$EVENT" =~ [[:space:]] ]]; then
        die "Invalid --event '$EVENT'"
    fi

    if [[ "$PLANNER" == "ompl_rrtconnect" ]]; then
        if [[ -n "$GAMMA_OVERRIDE" || -n "$GOAL_BIAS_OVERRIDE" || "$NO_REWIRE" == true ]]; then
            die "--gamma-factor, --goal-bias, and --no-rewire are not supported for ompl_rrtconnect"
        fi
    fi

    if [[ "$SUITE" == false ]]; then
        [[ -f "$SCENE" ]] || die "Scene file not found: $SCENE"
        parse_scene_dim "$SCENE" >/dev/null
    fi
}

load_planner_options() {
    local options_json="$TMP_DIR/options.json"
    local opts_line
    opts_line="$(
        python3 -B - "$REPO_ROOT/scripts" "$PLANNER" "$ETA_OVERRIDE" "$GAMMA_OVERRIDE" "$GOAL_BIAS_OVERRIDE" "$NO_REWIRE" "$options_json" <<'PY'
import json
import math
import sys
from pathlib import Path

scripts_dir, planner, eta_ovr, gamma_ovr, bias_ovr, no_rewire_str, out_path = sys.argv[1:8]
sys.path.insert(0, scripts_dir)
import as14_selected as sel


def parse_pos_float(label: str, raw: str) -> float:
    try:
        val = float(raw)
    except ValueError as exc:
        raise SystemExit(f"profile.sh: Invalid {label}: {raw}") from exc
    if not math.isfinite(val) or val <= 0.0:
        raise SystemExit(f"profile.sh: {label} must be finite and > 0, got {raw}")
    return val


def parse_prob(label: str, raw: str) -> float:
    try:
        val = float(raw)
    except ValueError as exc:
        raise SystemExit(f"profile.sh: Invalid {label}: {raw}") from exc
    if not math.isfinite(val) or val < 0.0 or val > 1.0:
        raise SystemExit(f"profile.sh: {label} must be in [0, 1], got {raw}")
    return val


if planner == "ompl_rrtconnect":
    opts = {
        "eta": float(sel.OMPL_OPTIONS["eta"]),
        "log_interval_ms": sel.RRT_STAR_OPTIONS["log_interval_ms"],
        "clearance_step": 0.2,
    }
    if eta_ovr:
        opts["eta"] = parse_pos_float("--eta", eta_ovr)
else:
    opts = {
        "eta": float(sel.RRT_STAR_OPTIONS["eta"]),
        "gamma_factor": float(sel.RRT_STAR_OPTIONS["gamma_factor"]),
        "goal_bias": float(sel.RRT_STAR_OPTIONS["goal_bias"]),
        "rewire": bool(sel.RRT_STAR_OPTIONS["rewire"]),
        "log_interval_ms": sel.RRT_STAR_OPTIONS["log_interval_ms"],
        "clearance_step": 0.2,
    }
    if eta_ovr:
        opts["eta"] = parse_pos_float("--eta", eta_ovr)
    if gamma_ovr:
        opts["gamma_factor"] = parse_pos_float("--gamma-factor", gamma_ovr)
    if bias_ovr:
        opts["goal_bias"] = parse_prob("--goal-bias", bias_ovr)
    if no_rewire_str == "true":
        opts["rewire"] = False

Path(out_path).write_text(json.dumps(opts, indent=2) + "\n", encoding="utf-8")
print(
    opts["eta"],
    opts["log_interval_ms"],
    opts["clearance_step"],
    opts.get("gamma_factor", "-"),
    opts.get("goal_bias", "-"),
    ("true" if opts["rewire"] else "false") if "rewire" in opts else "-",
)
PY
    )"
    read -r OPT_ETA OPT_LOG_INTERVAL_MS OPT_CLEARANCE_STEP OPT_GAMMA_FACTOR OPT_GOAL_BIAS OPT_REWIRE <<< "$opts_line"
}

parse_scene_dim() {
    local scene_file="$1"
    python3 -B - "$scene_file" <<'PY'
import sys
from pathlib import Path

path = Path(sys.argv[1])
if not path.is_file():
    raise SystemExit(f"profile.sh: Scene file not found: {path}")
dims = []
for line in path.read_text(encoding="utf-8").splitlines():
    tokens = line.partition("#")[0].split()
    if tokens and tokens[0] == "dim":
        if len(tokens) != 2:
            raise SystemExit(f"profile.sh: Malformed dim line in {path}: {line}")
        try:
            dim = int(tokens[1])
        except ValueError as exc:
            raise SystemExit(f"profile.sh: Non-integer dim in {path}: {tokens[1]}") from exc
        if dim <= 0:
            raise SystemExit(f"profile.sh: Non-positive dim in {path}: {dim}")
        dims.append(dim)
if len(dims) != 1:
    raise SystemExit(f"profile.sh: Expected single dim declaration in {path}, found {dims}")
print(dims[0])
PY
}

ensure_binary() {
    if [[ "$BINARY_EXPLICIT" == false ]]; then
        BINARY="$BUILD_DIR/imp_bench"
        if [[ "$SKIP_BUILD" == false ]]; then
            cmake -S "$REPO_ROOT" -B "$BUILD_DIR" \
                -DCMAKE_BUILD_TYPE=Release \
                -DCMAKE_CXX_FLAGS_RELEASE="-O3 -DNDEBUG -g -fno-omit-frame-pointer" \
                -DIMP_BUILD_TESTS=OFF
            cmake --build "$BUILD_DIR" --parallel --target imp_bench
        fi
    fi
    [[ -x "$BINARY" ]] || die "imp_bench binary not found or not executable: $BINARY"
}

resolve_perf() {
    local search_glob="${PERF_SEARCH_GLOB:-/usr/lib/linux-tools-*/perf}"
    if [[ -n "${PERF_BIN:-}" ]]; then
        local resolved_override=""
        if [[ "$PERF_BIN" == */* ]]; then
            [[ -x "$PERF_BIN" ]] && resolved_override="$PERF_BIN"
        else
            resolved_override="$(command -v "$PERF_BIN" 2>/dev/null || true)"
        fi
        if [[ -n "$resolved_override" ]] && "$resolved_override" --version >/dev/null 2>&1; then
            PERF_BIN_RESOLVED="$resolved_override"
            return 0
        fi
        die "PERF_BIN='$PERF_BIN' is not executable or failed '--version'. Install perf with: sudo apt-get install -y linux-tools-generic"
    fi

    local path_perf=""
    path_perf="$(command -v perf 2>/dev/null || true)"
    if [[ -n "$path_perf" ]] && "$path_perf" --version >/dev/null 2>&1; then
        PERF_BIN_RESOLVED="$path_perf"
        return 0
    fi

    local fallback=""
    fallback="$(python3 -B - "$search_glob" <<'PY'
import glob
import os
import re
import subprocess
import sys


def version_key(path: str):
    return [(0, int(tok)) if tok.isdigit() else (1, tok) for tok in re.split(r"(\d+)", path)]


candidates = [
    p for p in glob.glob(sys.argv[1])
    if os.path.isfile(p) and os.access(p, os.X_OK)
]
candidates.sort(key=version_key, reverse=True)
for cand in candidates:
    proc = subprocess.run([cand, "--version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    if proc.returncode == 0:
        print(cand)
        break
PY
)"
    if [[ -n "$fallback" ]]; then
        PERF_BIN_RESOLVED="$fallback"
        return 0
    fi

    die "No working 'perf' binary found (checked PATH and '$search_glob'). Install perf with: sudo apt-get update && sudo apt-get install -y linux-tools-generic"
}

resolve_event() {
    if [[ "$EVENT" != "auto" ]]; then
        RESOLVED_EVENT="$EVENT"
        return 0
    fi

    local probe_data="$TMP_DIR/probe_perf.data"
    local probe_log="$TMP_DIR/probe_perf.log"
    local chosen=""
    local candidate
    for candidate in cycles cpu-clock task-clock; do
        rm -f -- "$probe_data"
        local rc=0
        "$PERF_BIN_RESOLVED" record -e "$candidate" -o "$probe_data" -- true >"$probe_log" 2>&1 || rc=$?
        if [[ $rc -eq 0 ]]; then
            local evlist_rc=0
            local evlist_out=""
            evlist_out="$("$PERF_BIN_RESOLVED" evlist -i "$probe_data" 2>/dev/null)" || evlist_rc=$?
            if [[ $evlist_rc -eq 0 && -n "${evlist_out//[[:space:]]/}" ]]; then
                if ! printf '%s\n' "$evlist_out" | grep -qE "(^|[/[:space:]])${candidate}([:/[:space:]]|$)"; then
                    rm -f -- "$probe_data"
                    continue
                fi
            fi
            rm -f -- "$probe_data"
            chosen="$candidate"
            break
        fi
        if grep -qiE 'perf_event_paranoid|permission denied|access to performance monitoring' "$probe_log"; then
            cat "$probe_log" >&2
            rm -f -- "$probe_data"
            die "perf cannot sample events due to kernel permission restrictions (perf_event_paranoid). Run: sudo sysctl -w kernel.perf_event_paranoid=-1"
        fi
    done
    rm -f -- "$probe_data"

    if [[ -z "$chosen" ]]; then
        [[ -s "$probe_log" ]] && cat "$probe_log" >&2
        die "Failed to find a working perf event (tried: cycles, cpu-clock, task-clock). Check kernel permissions: sudo sysctl -w kernel.perf_event_paranoid=-1"
    fi
    RESOLVED_EVENT="$chosen"
}

run_one_profile() {
    local scene_path="$1"
    local out_dir="$2"
    local run_idx="$3"

    local scene_dim
    scene_dim="$(parse_scene_dim "$scene_path")"

    mkdir -p -- "$out_dir"
    rm -f -- "$out_dir/perf.data" "$out_dir/perf.data.old" "$out_dir/perf_report.txt" "$out_dir/metadata.json"

    local run_tmp="$TMP_DIR/run_${run_idx}"
    mkdir -p -- "$run_tmp"
    local tmp_csv="$run_tmp/run.csv"
    local record_err="$run_tmp/perf_record.err"
    local tmp_report="$run_tmp/perf_report.txt"
    local tmp_meta="$run_tmp/metadata.json"

    local imp_cmd=(
        "$BINARY"
        --planner "$PLANNER"
        --scene "$scene_path"
        --seed "$SEED"
        --run-id "$SEED"
        --time-ms "$TIME_MS"
        --eta "$OPT_ETA"
        --log-interval-ms "$OPT_LOG_INTERVAL_MS"
        --clearance-step "$OPT_CLEARANCE_STEP"
    )
    if [[ "$PLANNER" != "ompl_rrtconnect" ]]; then
        imp_cmd+=(
            --gamma-factor "$OPT_GAMMA_FACTOR"
            --goal-bias "$OPT_GOAL_BIAS"
        )
        if [[ "$OPT_REWIRE" == "false" ]]; then
            imp_cmd+=(--no-rewire)
        fi
    fi
    imp_cmd+=(--out "$tmp_csv")

    local perf_cmd=(
        "$PERF_BIN_RESOLVED" record
        -F "$FREQ"
        -e "$RESOLVED_EVENT"
        --call-graph "$CALL_GRAPH"
        -o "$out_dir/perf.data"
        --
        "${imp_cmd[@]}"
    )

    local rc=0
    "${perf_cmd[@]}" 2>"$record_err" || rc=$?
    if [[ -s "$record_err" ]]; then
        cat "$record_err" >&2
    fi
    if [[ $rc -ne 0 ]]; then
        rm -f -- "$out_dir/perf.data" "$out_dir/perf.data.old"
        if grep -qiE 'perf_event_paranoid|permission denied|access to performance monitoring' "$record_err"; then
            die "perf record failed due to kernel permission restrictions (perf_event_paranoid). Run: sudo sysctl -w kernel.perf_event_paranoid=-1"
        fi
        die "perf record failed with exit code $rc"
    fi
    if [[ ! -s "$out_dir/perf.data" ]]; then
        rm -f -- "$out_dir/perf.data" "$out_dir/perf.data.old"
        die "perf record produced an empty or missing perf.data in '$out_dir'"
    fi
    if [[ ! -s "$tmp_csv" ]]; then
        rm -f -- "$out_dir/perf.data" "$out_dir/perf.data.old"
        die "imp_bench did not produce CSV output at '$tmp_csv'"
    fi

    {
        echo "=== Flat Profile (Self Time, --no-children) ==="
        "$PERF_BIN_RESOLVED" report --stdio --demangle --no-children --percent-limit 0.5 -i "$out_dir/perf.data"
        echo ""
        echo "=== Call-Graph Profile (Children) ==="
        "$PERF_BIN_RESOLVED" report --stdio --demangle --percent-limit 0.5 -i "$out_dir/perf.data"
    } >"$tmp_report"
    mv -- "$tmp_report" "$out_dir/perf_report.txt"

    printf '%s\0' "${imp_cmd[@]}" >"$run_tmp/imp_cmd.nul"
    printf '%s\0' "${perf_cmd[@]}" >"$run_tmp/perf_cmd.nul"

    python3 -B - \
        "$REPO_ROOT" "$BUILD_DIR" "$BINARY_EXPLICIT" "$BINARY" \
        "$PLANNER" "$scene_path" "$scene_dim" "$SEED" "$TIME_MS" \
        "$TMP_DIR/options.json" "$PERF_BIN_RESOLVED" "$RESOLVED_EVENT" "$FREQ" "$CALL_GRAPH" \
        "$out_dir/perf.data" "$tmp_csv" "$run_tmp/imp_cmd.nul" "$run_tmp/perf_cmd.nul" "$tmp_meta" <<'PY'
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import subprocess
import sys

(
    repo_root_str,
    build_dir_str,
    binary_explicit_str,
    binary_str,
    planner,
    scene_str,
    dim_str,
    seed_str,
    time_ms_str,
    options_json_str,
    perf_binary,
    perf_event,
    perf_freq_str,
    perf_call_graph,
    perf_data_str,
    csv_str,
    imp_nul_str,
    perf_nul_str,
    out_meta_str,
) = sys.argv[1:20]


def read_nul_args(path: Path) -> list[str]:
    raw = path.read_bytes()
    return [part.decode("utf-8", errors="surrogateescape") for part in raw.split(b"\0")[:-1]]


def read_cmake_build_info(build_dir: Path, binary_explicit: bool) -> tuple[str, str]:
    default_type = "Release"
    default_flags = "-O3 -DNDEBUG -g -fno-omit-frame-pointer"
    if binary_explicit:
        return default_type, default_flags
    cache = build_dir / "CMakeCache.txt"
    if not cache.is_file():
        return default_type, default_flags
    build_type = default_type
    cxx_flags = default_flags
    for line in cache.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("CMAKE_BUILD_TYPE:"):
            val = line.partition("=")[2].strip()
            if val:
                build_type = val
        elif line.startswith("CMAKE_CXX_FLAGS_RELEASE:"):
            val = line.partition("=")[2].strip()
            if val:
                cxx_flags = val
    return build_type, cxx_flags


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(65536):
            h.update(chunk)
    return h.hexdigest()


def read_git_commit(repo_root: Path) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo_root), "rev-parse", "HEAD"],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        check=False,
    )
    if proc.returncode == 0 and proc.stdout.strip():
        return proc.stdout.strip()
    return "unknown"


def read_perf_version(perf_bin: str) -> str:
    proc = subprocess.run(
        [perf_bin, "--version"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=False,
    )
    if proc.returncode == 0 and proc.stdout.strip():
        return proc.stdout.strip().splitlines()[0]
    return "unknown"


def read_cpu_model() -> str:
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.is_file():
        lines = cpuinfo.read_text(encoding="utf-8", errors="replace").splitlines()
        for prefix in ("model name", "hardware"):
            for line in lines:
                if ":" in line:
                    key, _, val = line.partition(":")
                    if key.strip().lower() == prefix and val.strip():
                        return val.strip()
    return platform.processor() or platform.machine() or "unknown"


def parse_csv_summary(csv_path: Path) -> dict:
    with csv_path.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        raise SystemExit(f"profile.sh: Empty CSV produced at {csv_path}")
    # OMPL writes its measured completion row early and pads replay rows with empty peak_memory_kb.
    actual = [r for r in rows if (r.get("peak_memory_kb") or "").strip()]
    last = actual[-1] if actual else rows[-1]

    def parse_int(val: str):
        val = (val or "").strip()
        return int(val) if val else None

    def parse_float(val: str):
        val = (val or "").strip()
        if not val:
            return None
        num = float(val)
        if math.isfinite(num):
            return num
        return "inf" if val.lower() == "inf" else None

    return {
        "iter": parse_int(last["iter"]),
        "elapsed_ms": parse_float(last["elapsed_ms"]),
        "best_cost": parse_float(last["best_cost"]),
        "collision_checks": parse_int(last["collision_checks"]),
        "nodes_expanded": parse_int(last["nodes_expanded"]),
        "peak_memory_kb": parse_int(last["peak_memory_kb"]),
    }


build_type, cxx_flags = read_cmake_build_info(Path(build_dir_str), binary_explicit_str == "true")
perf_data_path = Path(perf_data_str)

metadata = {
    "command": read_nul_args(Path(imp_nul_str)),
    "perf_command": read_nul_args(Path(perf_nul_str)),
    "planner": planner,
    "scene": scene_str,
    "scene_id": Path(scene_str).stem,
    "dim": int(dim_str),
    "seed": int(seed_str),
    "time_ms": int(time_ms_str),
    "planner_options": json.loads(Path(options_json_str).read_text(encoding="utf-8")),
    "build_type": build_type,
    "cxx_flags": cxx_flags,
    "binary": binary_str,
    "binary_sha256": file_sha256(Path(binary_str)),
    "git_commit": read_git_commit(Path(repo_root_str)),
    "perf_binary": perf_binary,
    "perf_version": read_perf_version(perf_binary),
    "perf_event": perf_event,
    "perf_freq": int(perf_freq_str),
    "perf_call_graph": perf_call_graph,
    "kernel": platform.release(),
    "cpu_model": read_cpu_model(),
    "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "perf_data_bytes": os.path.getsize(perf_data_path),
    "run_csv_summary": parse_csv_summary(Path(csv_str)),
}

Path(out_meta_str).write_text(json.dumps(metadata, indent=2, allow_nan=False) + "\n", encoding="utf-8")
PY
    mv -- "$tmp_meta" "$out_dir/metadata.json"
}

main() {
    parse_args "$@"
    validate_inputs

    TMP_DIR="$(mktemp -d)"

    load_planner_options
    ensure_binary
    resolve_perf
    resolve_event

    if [[ "$SUITE" == true ]]; then
        local suite_scenes=("c1_b" "c2_w02" "c3_4d_a")
        local idx=0
        local sid
        for sid in "${suite_scenes[@]}"; do
            local rel_scene="scenes/test/${sid}.scene"
            local scene_file="$rel_scene"
            if [[ ! -f "$scene_file" ]]; then
                scene_file="$REPO_ROOT/$rel_scene"
            fi
            local sub_out="$OUT_DIR/${sid}_${PLANNER}_seed${SEED}"
            run_one_profile "$scene_file" "$sub_out" "$idx"
            idx=$((idx + 1))
        done
    else
        run_one_profile "$SCENE" "$OUT_DIR" 0
    fi
}

main "$@"
