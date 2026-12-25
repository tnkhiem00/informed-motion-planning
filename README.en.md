# Informed Motion Planning

[Tiếng Việt](README.md) · **English**

Course project for **Advanced Algorithms** — Topic 1: *Informed & Batch Sampling-based Planning* (**RRT\***, **Informed RRT\***, and **OMPL RRT-Connect** baseline in continuous spaces $\mathbb{R}^2$–$\mathbb{R}^4$).

## Overview

- **Problem:** Find the shortest collision-free path from a start state to a goal state in continuous 2D–4D environments with axis-aligned bounding-box (AABB) obstacles.
- **Core idea:** **RRT\*** is asymptotically optimal but samples uniformly over the entire state space and converges slowly; **Informed RRT\*** restricts sampling directly to the *hyperellipsoid* containing every path that could improve upon the current best cost $c_{\text{best}}$, accelerating convergence markedly—especially as dimensionality increases.
- **Two-tier architecture:**
  ```text
  scene + config + seed ──▶ C++17 Core (imp_bench / imp_optimal) ──▶ CSV/meta ──▶ Python (stats, figures, animation)
  ```

---

## Quick Start

Host prerequisites: **Docker** (Docker Desktop on macOS or local rootful Docker Engine on Linux), **Bash**, and **Python 3.10+**. See [docs/setup.md](docs/setup.md) for detailed instructions (including native builds on Ubuntu 22.04).

```bash
# 1. Build the Ubuntu 22.04 environment (GCC, CMake, Eigen3, OMPL 1.5.2, GoogleTest, Python)
docker compose build dev

# 2. Quick check: Release build, full CTest (238 tests) + Python tests + 10 pilot runs
bash scripts/reproduce_all.sh --quick

# 3. Full reproduction: all 2,150 runs + 2D optimal costs + tables & 34 PDF plots (~1h20–1h45)
bash scripts/reproduce_all.sh --full

# 4. Render demo animation videos illustrating tree growth & informed ellipse (C1 & C2)
docker compose run --rm dev bash scripts/make_demo_videos.sh
```

> **Do not want to re-run all 2,150 experiments?** Download the official raw dataset from the GitHub Release (see [Restoring the Official Dataset](#restoring-the-official-dataset)) and run `python3 analysis/run_analysis.py` inside Docker (~tens of seconds).

---

## Project Structure & Code Separation

```text
├── include/imp/          # Header-only C++17 core library (templated on dimension D = 2, 3, 4)
├── src/                  # Entry points (imp_bench, imp_optimal) and OMPL RRT-Connect adapter
├── bonus/                # Part II (optional, BUILD_BONUS=ON): VAMP v0.6.4 integration, FK+CC profiler, 15 Panda problems & AS16 runner
├── scenes/               # 12 test scenes + tuning set across problem classes C1, C2, C3
├── scripts/              # Parameter tuning, batch runner, 1-command reproduction (--quick/--full/--bonus), profiling & acceptance
├── analysis/             # Statistical analysis pipelines (AS11 & AS20 Panda), PDF plotting, animation, Planner Arena
├── tests/                # C++ (GoogleTest/CTest) and Python (unittest) unit tests
├── results/              # CSV/LaTeX tables, PDF figures (34 AS11 + 2 AS20), dataset checksums & CPU profiling
├── report/               # Complete LaTeX technical report covering all 9 SRS sections (AS17, AS21–AS25)
└── docs/                 # SRS, design docs, setup guide, Part I acceptance record, slides & video script (AS18, AS21, AS23, AS25)
```

### Custom Implementation vs. External Libraries (SRS §2.2)

| Component | Scope | Source Location |
| :--- | :--- | :--- |
| **Core algorithms & data structures** | **Team-implemented in C++17** (`kd-tree`, `Tree`, `CollisionChecker`, `PathMetrics`, `HyperellipsoidSampler`, `RRT*`, `Informed RRT*`, 2D Visibility Graph + Dijkstra, benchmark runner & CSV logger) | `include/imp/*.hpp`, `src/bench_main.cpp`, `src/optimal_main.cpp` |
| **Experiment, statistics & visualization pipeline** | **Team-implemented in Python/Bash** (scene generation, AS14 tuning, batch execution & reproduction, Mann–Whitney U tests, plots, animations, profiling, §I.9 verifier) | `scripts/*`, `analysis/*`, `tests/*.py` |
| **Comparison baseline** | **OMPL 1.5.2** — uses only `ompl::geometric::RRTConnect` via an adapter sharing the team's `CollisionChecker` | `src/ompl_rrtconnect.cpp`, `src/ompl_adapters.hpp` |
| **Part II — Panda experiment reproduction (VAMP)** | **VAMP v0.6.4** (pinned commit `8fd768f9974a185a8aa2b4f370e595a8c3ca13cf`): Panda 7-DoF model, SIMD collision checker, and planners `fcit`, `aorrtc`, `rrtc` | `bonus/CMakeLists.txt` (FetchContent) |
| **Part II — Measurement & analysis tooling** | **Team-implemented**: `VAMP_CC_PROFILE` profiler patch (`0001-profile-fkcc.patch`, `profile.hpp`), `imp_bonus_bench` harness, `.prob` converter & parity checker, AS16 batch runner, ON/OFF overhead measurement, clock calibration & AS20 analysis | `bonus/*`, `analysis/bonus.py`, `analysis/bonus_clock.cpp`, `analysis/tests/test_as20.py` |
| **Infrastructure libraries** | **Eigen3** (vectors/matrices for hyperellipsoid), **Boost** (OMPL dependency), **GoogleTest** (C++ unit tests), `numpy`/`scipy`/`pandas`/`matplotlib` (Python analysis) | `CMakeLists.txt`, `analysis/requirements.txt` |

---

## Reproducing Experiments & Official Dataset

### Experiment Matrix

Default parameters were tuned on `scenes/tune/` and frozen in [scripts/as14_selected.py](scripts/as14_selected.py): `eta = 2.0`, `gamma_factor = 1.1`, `goal_bias = 0.2`, `rewire = true`, `clearance_step = 0.2`, `log_interval_ms = 20`; time budgets are `2,000 ms` (2D) and `5,000 ms` (3D/4D).

| Experiment | Configuration | Runs |
| :--- | :--- | ---: |
| **Main** | `rrt_star`, `informed_rrt_star`, `ompl_rrtconnect` × 12 scenes (`scenes/test/`) × seeds `0–49` | 1,800 |
| **Ablation (OFAT)** | `informed_rrt_star` on `c1_b` × 7 variants (`reference`, `gamma` 0.5/2/4, `goal_bias` 0/0.05, `no_rewire`) × seeds `0–49` | 350 |
| **Total** | Sequential execution, 1 process/run (nominal budget total `6,100 s`) | **2,150** |

### Running Reproduction from Scratch

```bash
# Inspect command configuration (without running benchmarks) and host environment
python3 -B scripts/run_experiments.py --dry-run --experiment main
python3 -B scripts/run_experiments.py --dry-run --experiment ablation
bash scripts/env_info.sh --host

# Quick smoke run (build + full CTest/Python tests + 10 pilot runs on c1_b seed 0)
bash scripts/reproduce_all.sh --quick

# Full run: build → tests → 2,150 runs → imp_optimal (2D) → manifest check → tables & plots
bash scripts/reproduce_all.sh --full

# (Optional) Generate and verify raw data only, skipping Python analysis
bash scripts/reproduce_all.sh --full --raw-only
```

If `--full` is interrupted, re-run the exact same command on the same checkout, host, and Docker image to resume from `results/raw/as13_manifest.json`.

### Restoring the Official Dataset

The official raw dataset for revision `ff25a8e` (2,150 runs, 4,300 CSV/meta files) is distributed via GitHub Release instead of Git history:

- **Archive:** [as13-official-data-ff25a8e.tar.gz](https://github.com/tnkhiem00/informed-motion-planning/releases/tag/as13-data-ff25a8e)
- **SHA-256 checksum:** [results/datasets/SHA256SUMS](results/datasets/SHA256SUMS)

```bash
# Verify integrity and extract at the repository root
sha256sum -c results/datasets/SHA256SUMS   # (when the .tar.gz sits in the checked directory)
tar -xzf as13-official-data-ff25a8e.tar.gz
```

After restoring `results/raw/`, `results/env.txt`, and `results/optimal.csv`, regenerate the analysis in Docker:

```bash
docker compose run --rm dev python3 analysis/run_analysis.py
```

---

## Tool-by-Tool Usage

### 1. Single Benchmark Run (`imp_bench`) & Unit Tests

Inside the Docker container (`docker compose run --rm dev bash`, working directory `/workspace`; for native Ubuntu builds replace `build-docker` with `build`):

```bash
cmake -S . -B build-docker -DCMAKE_BUILD_TYPE=Release -DIMP_USE_SYSTEM_GTEST=ON
cmake --build build-docker --parallel

# Run all 238 C++ unit tests (KdTree, Collision, Sampler, Tree, RRTStar, OMPL, CLI...)
ctest --test-dir build-docker --no-tests=error --output-on-failure

# Run a single Informed RRT* trial (2D/3D/4D)
./build-docker/imp_bench \
  --planner informed_rrt_star --scene scenes/test/c1_b.scene \
  --seed 0 --run-id 0 --time-ms 2000 --eta 2.0 --gamma-factor 1.1 --goal-bias 0.2 \
  --log-interval-ms 20 --out results/raw/smoke/informed.csv

# Run the OMPL RRT-Connect baseline
./build-docker/imp_bench \
  --planner ompl_rrtconnect --scene scenes/test/c2_w06.scene \
  --seed 7 --run-id 7 --time-ms 2000 --eta 2.0 --log-interval-ms 20 \
  --out results/raw/smoke/ompl.csv
```

> See [docs/cli-and-formats.md](docs/cli-and-formats.md) for exit codes, OMPL CSV replay/completion row conventions, and the `--dump-tree` format.

### 2. 2D Reference Optimal Cost (`imp_optimal`)

```bash
./build-docker/imp_optimal --scene scenes/test/c1_b.scene --out build-docker/optimal.csv
ctest --test-dir build-docker -R '^Optimal' --output-on-failure
```

This tool accepts **2D** scenes only, constructs a Visibility Graph (inflating obstacle corners outward by a small tolerance $\varepsilon$), and runs Dijkstra's algorithm to produce `scene_id,c_star` for computing *optimality gap*. See [docs/cli-and-formats.md](docs/cli-and-formats.md#3-chi-tiết-công-cụ-tính-chi-phí-tham-chiếu-2d-imp_optimal) for batch filtering of 2D scenes and $\varepsilon$ tolerance limits.

### 3. Statistical Analysis & Demo Animations

```bash
# Generate all CSV/LaTeX tables, 34 PDF plots, and planner_arena.db (see analysis/README.md)
docker compose run --rm dev python3 analysis/run_analysis.py

# Render MP4 videos & final-frame PNGs for C1 (c1_a) and C2 (c2_w06) under results/videos/
docker compose run --rm dev bash scripts/make_demo_videos.sh
```

See [analysis/README.md](analysis/README.md) for detailed descriptions of the generated tables and plots.

### 4. CPU Profiling & Part I Acceptance Checks

**CPU profiling (`perf`, native Linux/WSL2):** run separately from benchmark timing runs on a host with `perf` and `kernel.perf_event_paranoid <= 0`. The script builds a Release binary with debug symbols (`-O3 -DNDEBUG -g -fno-omit-frame-pointer`) into `build-profile/`, selects a compatible `perf` binary and event (`--event auto`, checking `perf evlist`), and emits `perf.data`, `perf_report.txt`, and `metadata.json`.

```bash
# Profile a single run
bash scripts/profile.sh --planner informed_rrt_star --scene scenes/test/c1_b.scene \
  --seed 0 --time-ms 10000 --out-dir results/profiling/custom

# Run the full 3-class suite: C1 (c1_b), C2 (c2_w02), C3 (c3_4d_a)
bash scripts/profile.sh --suite --out-dir results/profiling --seed 0 --time-ms 10000
```

**Automated verification of the 5 Part I acceptance criteria (§I.9) & unit tests:**

```bash
# Quick check of §I.9 artifacts in the current workspace
python3 -B scripts/verify_phase1.py

# Strict check of all 5 criteria against a clean reproduction (including CTest & 6 Python suites in Docker)
# (When checking a workspace built per docs/setup.md, omit --root and use the default --build-dir build-docker)
python3 -B scripts/verify_phase1.py \
  --root /tmp/imp-as15-repro \
  --run-tests --use-docker-tests --build-dir build-as13-repro \
  --videos-dir /tmp/imp-as15-repro/results/videos \
  --repro-dir /tmp/imp-as15-repro \
  --strict

# Run unit tests for profiling and acceptance verification scripts
python3 -B tests/test_profile.py -v
python3 -B tests/test_verify_phase1.py -v
```

---

## Part I Results Included in the Repository

| Artifact | Path | Contents |
| :--- | :--- | :--- |
| **Statistical & hypothesis-test tables** | `results/tables/` | `as11_summary`, `as11_mann_whitney` (114 $p$-value pairs), `as11_optimality_gap` (`.csv` & `.tex`), `as11_runs.csv` (2,150 runs), `as14_*.csv` |
| **Experiment plots** | `results/figures/` | 34 PDFs: 12 `cost–time`, 12 `success–time`, 8 `optimality gap` (2D), `runtime_loglog.pdf`, `c1_b_ablation.pdf` |
| **CPU profiling (C1/C2/C3)** | [results/profiling/README.md](results/profiling/README.md) | 3 sets of `perf.data`, `perf_report.txt`, and `metadata.json` with hotspot analysis |
| **Part I acceptance record** | [docs/acceptance-phase1.md](docs/acceptance-phase1.md) | All **5/5 §I.9 criteria (`PASS`)**, verified via clean reproduction from scratch |

---

## Part II — FCIT\* Extension on Panda 7-DoF (VAMP)

The extension is isolated inside `bonus/` (`BUILD_BONUS=OFF` by default, so Part I builds and tests are unaffected). It performs an **empirical reproduction** of FCIT\* versus AORRTC and RRT-Connect on 15 MotionBenchMaker Panda 7-DoF problems (`table_pick`, `bookshelf_small`, `cage`; 5 problems × 50 seeds per environment = **2,250 runs**), paired with custom collision-checking fraction (`cc_fraction`) profiling and ON/OFF overhead evaluation.

- **Hardware requirement:** **`x86_64` CPU with `x86-64-v3` (AVX2, BMI2)** (other architectures fail during CMake configuration; AMD64 Docker emulation on Apple Silicon supports compile checks only).
- **Pinned VAMP version:** `v0.6.4` — commit `8fd768f9974a185a8aa2b4f370e595a8c3ca13cf` (fetched via `FetchContent` with [`bonus/patches/0001-profile-fkcc.patch`](bonus/patches/0001-profile-fkcc.patch) applied).

```bash
# Inspect the 2,250-run matrix (no build required)
bash scripts/reproduce_all.sh --bonus --dry-run

# Build Release + VAMP_CC_PROFILE=ON, run AS19 CTests + AS16 unit tests, then pilot / full matrix
bash scripts/reproduce_all.sh --bonus --pilot
bash scripts/reproduce_all.sh --bonus
```

See [bonus/README.md](bonus/README.md) and [analysis/README.md](analysis/README.md#phân-tích-panda-as20) for ON/OFF build instructions, 45/45 C++/Python problem parity checks, overhead measurement, and statistical analysis details.

| Part II & Phase 2 Artifacts | Path | Contents |
| :--- | :--- | :--- |
| **Spike evidence & GO decision** | [bonus/SPIKE.md](bonus/SPIKE.md) | `fkcc` call-site analysis, planner settings, GO decision & completion status |
| **Panda 7-DoF results (summary)** | [results/tables/as20/README.md](results/tables/as20/README.md) | 2,250 runs (0 timeouts, 194 planner-budget exhausted), comparison with Table I; FCIT\* achieves 100% across all 3 environments (`table_pick` 1.385 ms / 5.49 rad; `bookshelf_small` 2.232 ms / 6.19 rad; `cage` 331.188 ms / 12.91 rad), RRTC/AORRTC achieve 100% / 87.6% / 73.6% |
| **Summary, test & overhead tables** | `results/tables/as20/` | `panda_summary.csv`, `panda_mann_whitney.csv` (Holm), `panda_overhead.csv` (90 ON/OFF pairs, 20 ns clock) |
| **Panda 7-DoF plots** | `results/figures/as20/` | `panda_collision.pdf` (`cc_fraction` median + IQR), `panda_success_cdf.pdf` |
| **LaTeX technical report** | [report/main.tex](report/main.tex) · [report/README.md](report/README.md) | Complete 9-section SRS report across all 5 members (including contribution table, AI disclosure & reproducibility guide) |
| **Slides & video script** | [docs/presentation/video-script.md](docs/presentation/video-script.md) | 20–25 min script (≥ 4 min/member), [slide-template.pptx](docs/presentation/slide-template.pptx) (23 slides, 16:9), [slides-khiem.pptx](docs/presentation/slides-khiem.pptx), [slides-long.pptx](docs/presentation/slides-long.pptx), [slides-hoang.pptx](docs/presentation/slides-hoang.pptx) |

---

## Documentation & References

- [Software Requirements Specification (SRS)](docs/requirements/SRS.md)
- [Environment Setup & Build Guide](docs/setup.md)
- [CLI, CSV/Tree-Dump Formats & Raw Verification Reference](docs/cli-and-formats.md)
- [Statistical Analysis & Plotting Guide](analysis/README.md)
- [Part II Guide — VAMP, Profiler & Panda Experiments](bonus/README.md)
- [Part I Design — Mandatory Core](docs/specifications/design/2026-11-17-part1-core-design.md)
- [Part II Design — FCIT\*/Panda/VAMP Extension](docs/specifications/design/2026-11-17-part2-bonus-design.md)
- [Master Plan](docs/specifications/plans/2026-11-18-master-plan.md) · [Contributing Guide](CONTRIBUTING.md)
- [Reference Papers](docs/papers_md/)

## Team Members

| Member | Primary Responsibilities | Plan |
| :--- | :--- | :--- |
| **Khiêm** *(lead)* | `kd-tree`, `Tree`, CPU profiling, reproduction checks & Part I acceptance; LaTeX outline & skeleton (AS17); report §1, §2, §3.1, §4.1–4.2, §6.3, §7, §9 & slides (AS21) | [plan-khiem](docs/specifications/plans/2026-11-18-plan-khiem.md) |
| **Vương** | CMake/scene scaffold, `HyperellipsoidSampler`, tree & ellipse animations; slide template & video script (AS18); report §3.2, §4.3 (AS22) | [plan-vuong](docs/specifications/plans/2026-11-18-plan-vuong.md) |
| **Long** | `RRT*`, `Informed RRT*`, parameter tuning; VAMP integration & FK+CC profiler (AS19); report §3.3, §4.4 & slides (AS23) | [plan-long](docs/specifications/plans/2026-11-18-plan-long.md) |
| **Bảo** | `CollisionChecker`, `imp_bench`, OMPL baseline, batch & reproduction pipeline; Panda experiments & overhead measurement (AS16); report §5.1–5.2, §6.1 (AS24) | [plan-bao](docs/specifications/plans/2026-11-18-plan-bao.md) |
| **Hoàng** | 3-class scene suite, `imp_optimal` (2D $c^*$), statistics & plots; Panda problems & analysis (AS20); report §5.3–5.4, §6.2 & slides (AS25) | [plan-hoang](docs/specifications/plans/2026-11-18-plan-hoang.md) |

## Main Branches

- `main`: accepted milestone snapshots (Part I merged via PR #19 and Part II via PR #34).
- `phase1-core`: Part I integration branch (C++17 core, experiments, analysis, and acceptance).
- `phase2-extension`: Part II integration branch (FCIT\*/Panda extension on VAMP, complete technical report AS17/AS21–AS25, and presentation slides/script AS18).
