# Panda VAMP spike — AS16 decision and AS19 evidence

**Status - GO.** On 9 December 2026, Bảo approved the AS16 Panda experiments in the team's Ubuntu 22.04 development environment on an x86-64-v3-compatible machine. AS19 ran all three C++ planners with collision profiling on the upstream Panda cage. The pinned upstream Python evaluator also solved all five selected `table_pick` problems with each planner. The sections below document the collision-check call sites, planner settings and stop limits used in the spike.

On Bảo's Apple M4 MacBook (macOS host, Apple Silicon ARM64 CPU), Docker built the Ubuntu 22.04 `linux/amd64` image and the Release `imp_bonus_bench` executable with `BUILD_BONUS=ON` and `VAMP_CC_PROFILE=ON`. The FCIT* cage smoke run (seed 0, 300 iterations maximum) exited before planning with code 3 and stderr `VAMP requires an x86-64-v3 CPU (AVX2, BMI2 and related features)`. The tested Apple Silicon Docker environment could compile the harness but did not expose the x86-64-v3 instruction set required to run it.

AS20's 15 official Panda problems and parity checker have been merged and integrated into the AS16 harness and runner. Bảo completed the AS16 implementation and local verification on the MacBook (bonus Python tests, AS13 regression tests, pilot/official matrix dry-runs and Docker `linux/amd64` Release ON/OFF compilation checks). Bảo will open the AS16 branch as one PR for Long to review, verify at runtime and run the official benchmarks in the team's Ubuntu 22.04 development environment on an x86-64-v3-compatible machine.

## Review fixes (08/12/2026)

- A FCIT* path containing only the start is unsolved despite being nonempty. The harness now requires at least two configurations and a finite cost. A completed unsolved run exits 0 with `best_cost=inf` and JSON `null` for first-solution time and final cost, matching the core batch convention. The optional bonus CTest exercises this case at one FCIT* iteration.
- The main AORRTC CSV row now reports first-solution time, iterations, cost and collision checks from one snapshot. The profile sidecar remains full-run data; metadata records the final optimization time, iterations and cost separately. This follows the first-solution metric in the Part II design. The AS16 batch adapter still needs to consume the bonus outputs explicitly; the existing `run_experiments.py` is AS13-specific.
- `--max-samples` is an explicit independent stop limit (default 100,000), recorded alongside `--max-iterations` in metadata. Both the XORShift stream and VAMP's internal `Distribution` are seeded. ARM is rejected at configure time because this harness currently uses the AVX2 XORShift implementation; there is no claimed ARM Halton path.
- The profiler overhead script verifies that ON counts checks and OFF does not, and rejects differing iterations/cost for matching outcomes. Earlier cage pilot timings are historical and should be rerun after these changes before any comparison. The official AS16 overhead and any clock-cost correction remain pending.
- A fresh `BUILD_BONUS=ON` Release configure/build passed with the revised patch; reconfigure and patch reapplication checks passed. Both AS19 CTests passed. Two paired ON/OFF seeds for each of FCIT*, AORRTC and RRTC matched in solve status, iterations and cost; these short timings were used only to check the script contract.

## Source and environment

- VAMP release v0.6.4, source commit `8fd768f9974a185a8aa2b4f370e595a8c3ca13cf` (release tag object `9369e3fa1966b007923a229e89b4f00c9833e347`). Do not use the moving `main` branch.
- Docker dev image: Ubuntu 22.04, GCC 11.4, CMake 3.22.1, x86_64. Container CPU exposes AVX2 and BMI2.
- Source checkout: ignored `build-as19-vamp-src/`. CMake output: ignored `build-as19-vamp/`.
- Configure command: `cmake -S build-as19-vamp-src -B build-as19-vamp -DCMAKE_BUILD_TYPE=Release -DVAMP_BUILD_PYTHON_BINDINGS=OFF -DVAMP_BUILD_CPP_DEMO=ON -DVAMP_LTO=OFF -DVAMP_FORCE_COLORED_OUTPUT=OFF -DVAMP_ARCH=-march=x86-64-v3`.
- CMake configure completed. Upstream CPM fetched `nigh` at `97130999440647c204e0265d05a997dbd8da4e70`, `pdqsort` at `b1ef26a55cdb60d236a5cb199c4234c704f46726`, and `SIMDxorshift` at `857c1a01df53cf1ee1ae8db3238f0ef42ef8e490`.
- `cmake --build build-as19-vamp --parallel 4` completed and produced `vamp_rrtc_example`. Running the upstream Panda cage example returned exit 0 and a 17-configuration path. At that initial step, this established a working VAMP C++ build and Panda RRTC execution on this machine; FCIT*/AORRTC and `table_pick` were checked later.
- The project target `imp_bonus_bench` also configures and builds with `BUILD_BONUS=ON`, VAMP at this pinned commit and `VAMP_ARCH=-march=x86-64-v3`. Its current input is the upstream Panda cage sample, not the AS20 MotionBenchMaker conversion. Smoke run with seed 0 and `--max-iterations 300`: `vamp_rrtc` solved (275 iterations, 8.702321 cost), `vamp_fcit` solved (2 iterations, 7.176180 cost), and `vamp_aorrtc` solved (301 iterations, 8.702321 cost). Each returned exit 0. Values are smoke evidence, not benchmark comparisons.
- Profiling patch applies to the clean Git index of the pinned VAMP checkout (`git apply --cached --check`) and matches the locally patched source (`git apply --reverse --check`). With `VAMP_CC_PROFILE=ON`, the cage smoke runs reported nonzero calls/time for all three planners: RRTC 254 calls, FCIT* 6,495 calls, AORRTC 287 calls. The OFF FCIT* build reported zero calls/time. These are validation samples; overhead and official MBM results are pending.
- A fresh `BUILD_BONUS=ON`, `VAMP_CC_PROFILE=ON` CMake configure without `FETCHCONTENT_SOURCE_DIR_VAMP` fetched pinned VAMP, applied the versioned patch, built `imp_bonus_bench`, and solved the Panda cage with FCIT* (6,495 FK+CC calls). This verifies the actual FetchContent path, not only a manually patched local checkout.
- A second fresh FetchContent build with the AORRTC first-solution patch also completed. With XORShift seed 0 and 10,000 iterations, all three planners solved the Panda cage. AORRTC recorded first cost `7.568182` at about 2–4 ms and final cost `5.687351` at about 60 ms. This confirms the returned final path differs from the first path.
- A clean `BUILD_BONUS=OFF` configure/build produced core `imp_bench` and its `--help` succeeded. Existing core CTest: 238/238 passed (13.32 s). The OFF bonus build produced the same costs as ON and zero `cc_calls`, `cc_ms`, `cc_fraction`.
- After switching to the design's ratio of median ON/OFF times, a new 10-seed pilot yielded `+13.892%` (RRTC), `+4.211%` (FCIT*), and `−3.784%` (AORRTC). These short runs are noisy. RRTC exceeds 10% in this pilot; do not publish its raw `cc_fraction` as final without separate clock-cost correction or a representative AS16 repeat. Raw pilot CSV is in ignored `results/raw/as19_smoke/`.
- AORRTC first-solution cost/time is captured before optimization. With XORShift seed 0 and 10,000 iterations, first cost was `7.568182`, final cost `5.687351`. The CSV `best_cost` records the first cost. A run writes profile CSV and JSON meta before the main CSV completion marker.
- A run without a solution records `best_cost=inf` and missing first-solution time (empty diagnostic CSV field and JSON `null`). The current harness returns exit code 0 for a completed run, including an unsolved one; earlier builds returned 4. The overhead script compares only ON/OFF pairs with matching solve status and reports solved and unsolved groups separately.
- After that filter, a 10-seed RRTC cage repeat (Release ON/OFF, 10,000 iterations, all 10 pairs solved) measured a ratio of median times of `+0.224%`. Individual paired ratios ranged from about `−43%` to `+42%`, confirming that the 1–3 ms cage timings are too noisy to resolve the 10% threshold reliably. This repeat does not replace the representative AS16 overhead measurement or clock-cost correction if its overhead exceeds 10%.

## Upstream `table_pick` feasibility spike (07/12/2026)

- Source: VAMP v0.6.4 at the pinned commit above, using its bundled `resources/panda/problems.tar.bz2`. The upstream converter `resources/problem_tar_to_pkl_json.py` produced `problems.pkl`; the evaluator marks zero-based list position 40 (source problem index 41) invalid, leaving 99/100 valid problems. VAMP Python bindings were built locally in an ignored build directory with Python 3.10 headers and the AS19 patch include path. This is a Python upstream spike, not an `imp_bonus_bench` `.prob` run.
- `scripts/evaluate_mbm.py` with `robot=panda`, `problem=table_pick`, one trial and upstream default Halton sampler solved 99/99 valid problems with FCIT*. Its default budget is 1,000,000 iterations, so this broad check is feasibility evidence only.
- For a bounded comparison, selected the first five valid problems (upstream indices 1–5), set `max_iterations=max_samples=10000`, `rrtc_max_iterations=10000` for AORRTC, `optimize=false` for FCIT* and `true` for AORRTC. The upstream script reported FCIT* 5/5, AORRTC 5/5 and RRTC 5/5 solved. Its post-planning simplification time is separate from planning time; these outputs are not benchmark results for the project.
- Reproduce after installing the pinned VAMP Python package with its `examples` dependencies and converting the bundled Panda archive (commands run from the VAMP checkout):

  ```bash
  python resources/problem_tar_to_pkl_json.py --robot panda
  python - <<'PY'
  import pickle
  from pathlib import Path
  from scripts.evaluate_mbm import main

  root = Path('resources/panda')
  data = pickle.loads((root / 'problems.pkl').read_bytes())
  selected = [item for item in data['problems']['table_pick'] if item['valid']][:5]
  data['problems'] = {'table_pick': selected}
  (root / 'table_pick_five.pkl').write_bytes(pickle.dumps(data))
  for planner in ('fcit', 'aorrtc', 'rrtc'):
      extra = {'rrtc_max_iterations': 10000} if planner == 'aorrtc' else {}
      main(robot='panda', planner=planner, dataset='table_pick_five.pkl',
           problem='table_pick', trials=1, max_iterations=10000,
           max_samples=10000, optimize=(planner == 'aorrtc'), **extra)
  PY
  ```

- The bundled archive and this spike remove the need to wait for AS20 merely to check planner feasibility on `table_pick`. AS20 still owns the official `.prob` conversion and C++/Python collision-validity cross-check; AS16 owns the representative ON/OFF overhead run and GO/NO-GO decision.

## Collision-check call sites at pinned source

- `src/impl/vamp/planning/validate.hh`: `validate_vector` calls `Robot::fkcc` or `fkcc_attach` at its initial block and each later block.
- `src/impl/vamp/planning/fcit.hh`: FCIT* calls `Robot::fkcc` directly during sample acceptance. Instrumenting only `validate_vector` would miss these checks.
- `rrtc.hh` and `aorrtc.hh` call `validate_vector` for edge validation. The three targeted planners are covered by the patched `validate_vector` and the direct FCIT* sample call. PRM has its own direct calls and is outside AS19's three-planner scope.

Count one FK+CC SIMD invocation as one `cc_call`; this is not a count of scalar robot configurations. Include sample checks and attachment checks. Record timing overhead using the same source and settings with profiling ON and OFF.

## Planner semantics

VAMP `rrtc` is its own RRT-Connect implementation, distinct from core `ompl_rrtconnect`. In `aorrtc.hh`, the initial solution is found by RRTC; `optimize=false` returns before AORRTC improvement. Keep optimization enabled for a genuine AORRTC comparison, and capture the first solution separately when reporting first-solution cost/time. FCIT* with `optimize=false` returns the first solution.

## AS16 & AS20 completion status (13/12/2026)

All follow-up tasks listed at the end of the spike have been completed and merged into `phase2-extension`:

- **AS16 official benchmark & overhead (commit `f952681`):** Executed sequentially on an x86-64-v3 host (AMD EPYC 9375F, Ubuntu 24.04.2, GCC 13.3, Release) for the full 2,250-run matrix (3 environments × 5 problems × 3 planners × 50 seeds; 2,056 solved, 194 budget-exhausted unsolved, 0 external timeouts) and 90 paired ON/OFF overhead runs (all 90 matched on status and workload).
- **AS20 analysis & calibration:** Summarized in [`results/tables/as20/README.md`](../results/tables/as20/README.md) with summary/Mann–Whitney/overhead CSVs in [`results/tables/as20/`](../results/tables/as20/), collision-fraction and success-CDF plots in [`results/figures/as20/`](../results/figures/as20/), reproducible script [`analysis/bonus.py`](../analysis/bonus.py) (with 20 ns host clock-cost calibration via [`analysis/bonus_clock.cpp`](../analysis/bonus_clock.cpp)), and regression tests in [`analysis/tests/test_as20.py`](../analysis/tests/test_as20.py).
