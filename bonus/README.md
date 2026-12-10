# AS19 VAMP integration and profiler

VAMP is pinned to source commit `8fd768f9974a185a8aa2b4f370e595a8c3ca13cf` (v0.6.4). `BUILD_BONUS` currently supports x86_64 only; the binary requires AVX2 and BMI2. Unsupported architectures fail at CMake configure. `BUILD_BONUS` remains OFF by default.

```bash
cmake -S . -B build-as19 -DCMAKE_BUILD_TYPE=Release -DBUILD_BONUS=ON -DVAMP_CC_PROFILE=ON
cmake --build build-as19 --target imp_bonus_bench --parallel
mkdir -p results/raw/as19_smoke
build-as19/bonus/imp_bonus_bench --planner vamp_fcit --seed 0 --max-iterations 10000 \
  --run-id 0 --out results/raw/as19_smoke/fcit.csv
```

`imp_bonus_bench` currently uses the Panda cage problem from the upstream C++ example. It runs `vamp_fcit`, `vamp_aorrtc`, or `vamp_rrtc`. With `--out FILE.csv`, it writes one core-format CSV row, `FILE.csv.profile.csv`, and `FILE.csv.meta`; without `--out`, it prints a diagnostic CSV to stdout. See the AS20 section below for the official `.prob` dataset and loader. The cage output is technical evidence for AS19, not AS16 experimental data.

The `.meta` file is JSON. An existing CSV or sidecar path is rejected before planning. The main CSV is published last as the completion marker. In a profiler OFF build, the core-format `collision_checks` field is blank because the checks were not counted.
A completed unsolved run exits with code 0 for batch compatibility, uses `best_cost=inf`, leaves `first_solution_ms` empty in the diagnostic CSV, and writes `first_solution_ms: null` and `final_cost: null` in metadata. Its elapsed time and collision profile remain available. Invalid arguments exit 2; output I/O errors exit 1.

Use `-DVAMP_CC_PROFILE=ON` to count and time FK+CC SIMD calls. The default OFF build prints zero `cc_calls` and `cc_ms`. The [patch](patches/0001-profile-fkcc.patch) instruments edge validation and FCIT* sample checks at the pinned VAMP revision. One call is one SIMD batch invocation. The patch also captures the initial AORRTC path before optimization: the main CSV uses first-solution `elapsed_ms`, `iter`, `best_cost` and `collision_checks`; the profile sidecar covers the full optimization run, and metadata records first-solution collision counts/time and final time, iterations and cost. For an unsolved run, the main CSV records completion time and iterations with `best_cost=inf`.

Seed `N` initializes a deterministic VAMP XORShift stream with keys `N+2` and `N+0x9e3779b97f4a7c15`; it also seeds VAMP's `Distribution` (`mt19937`) used during AORRTC optimization. `--max-iterations` defaults to 5,000 and `--max-samples` to 100,000; both stop limits are independent and recorded in metadata. The same seed and settings are used for paired ON/OFF runs. The profiler overhead pilot can be repeated with:

```bash
python3 bonus/measure_overhead.py --off build-as19-off/bonus/imp_bonus_bench \
  --on build-as19-on/bonus/imp_bonus_bench --planner vamp_fcit --seeds 10
```

Build the ON and OFF binaries from the same source commit and Release flags. The script requires OFF to have zero collision counts and ON to count checks; matching outcomes must also have matching iterations and costs. It reports the ratio of median ON/OFF times for paired seeds with the same solve outcome, separately for solved and unsolved runs. Mismatched outcomes are excluded with a warning. Short cage timings are noisy. Earlier 10-seed pilots measured +13.9% and +0.224% for RRTC, with the latter's individual paired ratios spanning about −43% to +42%. These pilot numbers predate the seed and output-contract fixes and do not resolve the design's 10% threshold. An official AS16 `cc_fraction` requires a representative overhead measurement and, if that exceeds 10%, separate clock-cost calibration and correction. Current CSV values remain raw measurements.

The pinned VAMP Python evaluator has also passed an upstream `table_pick` feasibility spike for all three planners on five valid problems with a 10,000-iteration budget. The AS20 section below documents the separate C++/Python comparison. See [SPIKE.md](SPIKE.md) for the exact scope, build evidence and remaining work.

## Bài toán Panda AS20

`bonus/problems/` chứa 15 bài MotionBenchMaker cho Panda, gồm các bài nguồn
1–5 của `table_pick`, `bookshelf_small` và `cage`. Dữ liệu lấy từ
`resources/panda/problems.tar.bz2` của [VAMP v0.6.4](https://github.com/KavrakiLab/vamp/tree/8fd768f9974a185a8aa2b4f370e595a8c3ca13cf).

Mỗi file `.prob` có hai dòng `start` và `goal`, mỗi dòng chứa bảy góc
khớp theo thứ tự Panda của VAMP. Các dòng vật cản dùng mét và radian.

| Dòng | Thứ tự giá trị |
| --- | --- |
| `sphere` | Tâm XYZ, bán kính |
| `box` | Tâm XYZ, Euler XYZ, nửa kích thước XYZ |
| `capsule` | Tâm XYZ, Euler XYZ, bán kính, chiều dài đoạn trục |

Loader `imp_bonus::loadPandaProblem` dùng được từ harness. Để sinh lại
và đối chiếu start, goal và đoạn thẳng với Python, chạy converter upstream
`python resources/problem_tar_to_pkl_json.py --robot panda` trong checkout
VAMP đã ghim. Sau đó chạy từ thư mục gốc của dự án với cùng môi trường Python.

```bash
cmake --build build-bonus --target imp_check_panda_problem
python bonus/convert_problems.py /path/to/vamp/resources/panda/problems.json \
  --checker build-bonus/bonus/imp_check_panda_problem
```
