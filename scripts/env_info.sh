#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

case "${1:-}" in
    --host)
        [[ $# == 1 ]] || exit 2
        image=$(docker compose config --images dev)
        exec python3 -B scripts/as13_workflow.py host "$image"
        ;;
    --container)
        [[ $# == 4 ]] || exit 2
        exec python3 -B scripts/as13_workflow.py record "$2" "$3" "$4"
        ;;
    *)
        echo 'Usage: env_info.sh --host | --container BINARY RESULTS_DIR {quick|full} < host.json' >&2
        exit 2
        ;;
esac
