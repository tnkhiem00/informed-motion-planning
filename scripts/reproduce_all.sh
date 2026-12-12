#!/usr/bin/env bash
set -euo pipefail

usage() {
    echo "Usage: bash scripts/reproduce_all.sh {--quick | --full [--raw-only] | --bonus [runner options]}"
}

parse_mode() {
    mode=
    raw_only=false
    for arg in "$@"; do
        case "$arg" in
            --quick|--full)
                [[ -z "$mode" ]] || { usage >&2; return 2; }
                mode=${arg#--}
                ;;
            --raw-only)
                [[ "$raw_only" == false ]] || { usage >&2; return 2; }
                raw_only=true
                ;;
            *) usage >&2; return 2 ;;
        esac
    done
    [[ -n "$mode" && ( "$raw_only" == false || "$mode" == full ) ]] || { usage >&2; return 2; }
}

run_workflow() {
    local mode=$1 destination=$2 build=$3 view=$4
    local binary="$build/imp_bench"
    local host
    IFS= read -r host
    if [[ -f "$destination/raw/as13_manifest.json" ]]; then
        [[ -x "$binary" && -x "$build/imp_optimal" ]] || { echo "Missing build for resume: $build" >&2; return 1; }
        echo "Reusing build for $destination/raw/as13_manifest.json"
    else
        cmake -S . -B "$build" -G 'Unix Makefiles' -DCMAKE_BUILD_TYPE=Release \
            -DIMP_BUILD_TESTS=ON -DIMP_USE_SYSTEM_GTEST=ON
        cmake --build "$build" --parallel 4
    fi
    ctest --test-dir "$build" --no-tests=error --output-on-failure
    python3 -B tests/test_tune_as14.py -v
    python3 -B -m unittest discover -s analysis/tests -v
    python3 -B tests/test_run_experiments.py -v
    python3 -B tests/test_as13_workflow.py -v
    bash scripts/env_info.sh --container "$binary" "$destination" "$mode" <<< "$host"

    local runner=(python3 -B scripts/run_experiments.py --binary "$binary"
        --output-root "$destination/raw" --host-record "$destination/raw/as13_host.json")
    if [[ "$mode" == quick ]]; then runner+=(--pilot); fi
    "${runner[@]}" --experiment main
    "${runner[@]}" --experiment ablation
    python3 -B scripts/as13_workflow.py optimal "$build/imp_optimal" "$destination"
    "${runner[@]}" --verify
    if [[ -n "$view" ]]; then
        python3 -B scripts/as13_workflow.py analysis-view "$destination/raw" "$view"
    fi
    echo "Validated $mode data: $destination/raw/as13_manifest.json, $destination/env.txt, $destination/optimal.csv"
}

main() {
    if [[ $# == 1 && "$1" == --help ]]; then usage; return; fi
    parse_mode "$@"
    cd "$(dirname "${BASH_SOURCE[0]}")/.."
    local destination=results build=build-as13-repro view= host image
    if [[ "$mode" == quick ]]; then
        local quick_root
        quick_root="build-as13-quick/$(git rev-parse --short=12 HEAD)"
        destination="$quick_root/results"
        build="$quick_root/build"
        for dir in build-as13-quick "$quick_root" "$destination" "$build"; do
            [[ ! -L "$dir" ]] || { echo "Quick path is a symlink: $dir" >&2; return 1; }
        done
    elif [[ "$raw_only" == false && ! -f analysis/run_analysis.py ]]; then
        echo 'AS11 unavailable: analysis/run_analysis.py is missing. Use --full --raw-only for validated data.' >&2
        return 1
    fi
    local host_args=(--host)
    if [[ "$mode" == full ]]; then host_args+=(--official); fi
    host=$(bash scripts/env_info.sh "${host_args[@]}")
    image=$(python3 -c 'import json, sys; print(json.load(sys.stdin)["image_id"])' <<< "$host")
    local container=(docker run --rm --init -i --hostname as13-bench --user "$(id -u):$(id -g)"
        -v "$PWD:/workspace" -w /workspace)
    mkdir -p "$build"
    if [[ "$mode" == full && "$raw_only" == false ]]; then
        view=$(mktemp -d "$build/as11-input.XXXXXX")
        local cleanup
        printf -v cleanup 'rm -rf -- %q' "$view"
        trap "$cleanup" EXIT
    fi
    # Quick and official timings share the same host CPUs
    "${container[@]}" "$image" flock -n -E 75 . bash -ec \
        'source scripts/reproduce_all.sh; run_workflow "$@"' as13 "$mode" "$destination" "$build" "$view" <<< "$host"
    if [[ "$mode" == quick ]]; then
        echo "Quick checks complete. AS11 quick inputs and outputs are not integrated."
    elif [[ "$raw_only" == true ]]; then
        echo "Official raw data complete. AS11 analysis was not requested."
    else
        "${container[@]}" -v "$PWD/$view:/workspace/results/raw:ro" "$image" python3 analysis/run_analysis.py
        echo "Official workflow complete including AS11 analysis (results/tables and results/figures)"
    fi
}

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
    if [[ ${1:-} == --bonus ]]; then
        shift
        cd "$(dirname "$0")/.."
        for arg in "$@"; do
            case "$arg" in
                --dry-run|--help|-h) exec python3 -B bonus/run_experiments.py "$@" ;;
            esac
        done

        cmake -S . -B build-panda-on -DCMAKE_BUILD_TYPE=Release -DBUILD_BONUS=ON \
            -DVAMP_CC_PROFILE=ON -DIMP_USE_SYSTEM_GTEST=ON -DIMP_BUILD_TESTS=ON
        cmake --build build-panda-on --target imp_bonus_bench --parallel 2
        ctest --test-dir build-panda-on -R '^as19_' --output-on-failure --no-tests=error
        python3 -B -m unittest discover -s bonus/tests -p test_as16_runner.py -v
        exec python3 -B bonus/run_experiments.py "$@"
    fi
    main "$@"
fi
