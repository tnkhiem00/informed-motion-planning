# AS19 VAMP spike — technical evidence

Status: AS19 integration and profiler are runnable on the upstream Panda cage. The `table_pick` feasibility check and official overhead measurement remain open for AS16/AS20. The AS16 GO/NO-GO decision belongs to Bảo and is not recorded here yet.

## Source and environment

- VAMP release v0.6.4, source commit `8fd768f9974a185a8aa2b4f370e595a8c3ca13cf` (release tag object `9369e3fa1966b007923a229e89b4f00c9833e347`). Do not use the moving `main` branch.
- Docker dev image: Ubuntu 22.04, GCC 11.4, CMake 3.22.1, x86_64. Container CPU exposes AVX2 and BMI2.
- Source checkout: ignored `build-as19-vamp-src/`. CMake output: ignored `build-as19-vamp/`.
- Configure command: `cmake -S build-as19-vamp-src -B build-as19-vamp -DCMAKE_BUILD_TYPE=Release -DVAMP_BUILD_PYTHON_BINDINGS=OFF -DVAMP_BUILD_CPP_DEMO=ON -DVAMP_LTO=OFF -DVAMP_FORCE_COLORED_OUTPUT=OFF -DVAMP_ARCH=-march=x86-64-v3`.
- CMake configure completed. Upstream CPM fetched `nigh` at `97130999440647c204e0265d05a997dbd8da4e70`, `pdqsort` at `b1ef26a55cdb60d236a5cb199c4234c704f46726`, and `SIMDxorshift` at `857c1a01df53cf1ee1ae8db3238f0ef42ef8e490`.
- `cmake --build build-as19-vamp --parallel 4` completed and produced `vamp_rrtc_example`. Running the upstream Panda cage example returned exit 0 and a 17-configuration path. This establishes a working VAMP C++ build and Panda RRTC execution on this machine. It does not establish FCIT*/AORRTC or `table_pick` yet.
- The project target `imp_bonus_bench` also configures and builds with `BUILD_BONUS=ON`, VAMP at this pinned commit and `VAMP_ARCH=-march=x86-64-v3`. Its current input is the upstream Panda cage sample, not the AS20 MotionBenchMaker conversion. Smoke run with seed 0 and `--max-iterations 300`: `vamp_rrtc` solved (275 iterations, 8.702321 cost), `vamp_fcit` solved (2 iterations, 7.176180 cost), and `vamp_aorrtc` solved (301 iterations, 8.702321 cost). Each returned exit 0. Values are smoke evidence, not benchmark comparisons.
- Profiling patch applies to the clean Git index of the pinned VAMP checkout (`git apply --cached --check`) and matches the locally patched source (`git apply --reverse --check`). With `VAMP_CC_PROFILE=ON`, the cage smoke runs reported nonzero calls/time for all three planners: RRTC 254 calls, FCIT* 6,495 calls, AORRTC 287 calls. The OFF FCIT* build reported zero calls/time. These are validation samples; overhead and official MBM results are pending.
- A fresh `BUILD_BONUS=ON`, `VAMP_CC_PROFILE=ON` CMake configure without `FETCHCONTENT_SOURCE_DIR_VAMP` fetched pinned VAMP, applied the versioned patch, built `imp_bonus_bench`, and solved the Panda cage with FCIT* (6,495 FK+CC calls). This verifies the actual FetchContent path, not only a manually patched local checkout.
- A second fresh FetchContent build with the AORRTC first-solution patch also completed. With XORShift seed 0 and 10,000 iterations, all three planners solved the Panda cage. AORRTC recorded first cost `7.568182` at about 2–4 ms and final cost `5.687351` at about 60 ms. This confirms the returned final path differs from the first path.
- A clean `BUILD_BONUS=OFF` configure/build produced core `imp_bench` and its `--help` succeeded. Existing core CTest: 238/238 passed (13.32 s). The OFF bonus build produced the same costs as ON and zero `cc_calls`, `cc_ms`, `cc_fraction`.
- After switching to the design's ratio of median ON/OFF times, a new 10-seed pilot yielded `+13.892%` (RRTC), `+4.211%` (FCIT*), and `−3.784%` (AORRTC). These short runs are noisy. RRTC exceeds 10% in this pilot; do not publish its raw `cc_fraction` as final without separate clock-cost correction or a representative AS16 repeat. Raw pilot CSV is in ignored `results/raw/as19_smoke/`.
- AORRTC first-solution cost/time is captured before optimization. With XORShift seed 0 and 10,000 iterations, first cost was `7.568182`, final cost `5.687351`. The CSV `best_cost` records the first cost. A run writes profile CSV and JSON meta before the main CSV completion marker.
- A run without a solution records `best_cost=inf`, missing first-solution time (empty diagnostic CSV field and JSON `null`), and exit code 4. The overhead script compares only ON/OFF pairs with matching solve status and reports solved and unsolved groups separately.
- After that filter, a 10-seed RRTC cage repeat (Release ON/OFF, 10,000 iterations, all 10 pairs solved) measured a ratio of median times of `+0.224%`. Individual paired ratios ranged from about `−43%` to `+42%`, confirming that the 1–3 ms cage timings are too noisy to resolve the 10% threshold reliably. This repeat does not replace the representative AS16 overhead measurement or clock-cost correction if its overhead exceeds 10%.

## Collision-check call sites at pinned source

- `src/impl/vamp/planning/validate.hh`: `validate_vector` calls `Robot::fkcc` or `fkcc_attach` at its initial block and each later block.
- `src/impl/vamp/planning/fcit.hh`: FCIT* calls `Robot::fkcc` directly during sample acceptance. Instrumenting only `validate_vector` would miss these checks.
- `rrtc.hh` and `aorrtc.hh` call `validate_vector` for edge validation. The three targeted planners are covered by the patched `validate_vector` and the direct FCIT* sample call. PRM has its own direct calls and is outside AS19's three-planner scope.

Count one FK+CC SIMD invocation as one `cc_call`; this is not a count of scalar robot configurations. Include sample checks and attachment checks. Record timing overhead using the same source and settings with profiling ON and OFF.

## Planner semantics

VAMP `rrtc` is its own RRT-Connect implementation, distinct from core `ompl_rrtconnect`. In `aorrtc.hh`, the initial solution is found by RRTC; `optimize=false` returns before AORRTC improvement. Keep optimization enabled for a genuine AORRTC comparison, and capture the first solution separately when reporting first-solution cost/time. FCIT* with `optimize=false` returns the first solution.

## Remaining spike evidence

- Smoke run on Panda `table_pick` for `fcit`, `aorrtc`, `rrtc`; all three have run only on upstream Panda cage so far.
- Load the official `.prob` dataset when Hoàng/AS20 supplies its schema; the current AS19 harness uses the upstream Panda cage example and deterministic XORShift seed on x86.
- Bảo records the AS16 GO/NO-GO decision, with technical evidence from this file, by 08/12.
