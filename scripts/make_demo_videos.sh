#!/usr/bin/env bash
# Rebuild the AS12 demo videos (C1, C2) from real imp_bench dumps.
#   docker compose run --rm dev bash scripts/make_demo_videos.sh
# Fixed seed + iteration budget (not time), so the dumps are reproducible.
set -euo pipefail
cd "$(dirname "$0")/.."

BUILD=${BUILD:-build-docker}
SEED=${SEED:-7}
ITERS=${ITERS:-20000}
# AS14 (scripts/as14_selected.py)
ETA=${ETA:-2.0}
GAMMA=${GAMMA:-1.1}
GOAL_BIAS=${GOAL_BIAS:-0.2}
RAW=results/raw/as12
OUT=results/videos

# System GoogleTest (libgtest-dev in the image): no network needed, tests stay enabled.
cmake -S . -B "$BUILD" -DCMAKE_BUILD_TYPE=Release -DIMP_USE_SYSTEM_GTEST=ON
cmake --build "$BUILD" --parallel --target imp_bench
mkdir -p "$RAW" "$OUT"

for scene in c1_a c2_w06; do
  name="${scene}_informed_seed${SEED}"
  rm -f "$RAW/$name.csv" "$RAW/$name.meta" "$RAW/$name.tree"
  "$BUILD/imp_bench" --planner informed_rrt_star --scene "scenes/test/$scene.scene" \
    --seed "$SEED" --run-id "$SEED" --max-iterations "$ITERS" \
    --eta "$ETA" --gamma-factor "$GAMMA" --goal-bias "$GOAL_BIAS" \
    --out "$RAW/$name.csv" --dump-tree "$RAW/$name.tree"
  python3 analysis/animate.py --scene "scenes/test/$scene.scene" --dump "$RAW/$name.tree" \
    --out "$OUT/$name.mp4" --png "$OUT/$name.png" \
    --title "Informed RRT* · $scene · seed $SEED"
done
