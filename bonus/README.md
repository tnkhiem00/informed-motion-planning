# AS19 VAMP integration and profiler

VAMP is pinned to source commit `8fd768f9974a185a8aa2b4f370e595a8c3ca13cf` (v0.6.4). `BUILD_BONUS` currently supports x86_64 only; the binary requires x86-64-v3 (including AVX2 and BMI2). Unsupported architectures fail at CMake configure. `BUILD_BONUS` remains OFF by default.

```bash
cmake -S . -B build-as19 -DCMAKE_BUILD_TYPE=Release -DBUILD_BONUS=ON -DVAMP_CC_PROFILE=ON
cmake --build build-as19 --target imp_bonus_bench --parallel
mkdir -p results/raw/as19_smoke
build-as19/bonus/imp_bonus_bench --planner vamp_fcit --seed 0 --max-iterations 10000 \
  --run-id 0 --out results/raw/as19_smoke/fcit.csv
```

`imp_bonus_bench` uses the upstream C++ Panda cage by default and accepts an official input via `--problem FILE.prob`. It runs `vamp_fcit`, `vamp_aorrtc`, or `vamp_rrtc`. With `--out FILE.csv`, it writes one core-format CSV row, `FILE.csv.profile.csv`, and `FILE.csv.meta`; without `--out`, it prints a diagnostic CSV to stdout. See the AS20 section below for the official `.prob` dataset and loader. The cage output is technical evidence for AS19, not AS16 experimental data.

The `.meta` file is JSON. An existing CSV or sidecar path is rejected before planning. The main CSV is published last as the completion marker. In a profiler OFF build, the core-format `collision_checks` field is blank because the checks were not counted.
A completed unsolved run exits with code 0 for batch compatibility, uses `best_cost=inf`, leaves `first_solution_ms` empty in the diagnostic CSV, and writes `first_solution_ms: null` and `final_cost: null` in metadata. Its elapsed time and collision profile remain available. Invalid arguments exit 2; output I/O errors exit 1.

Use `-DVAMP_CC_PROFILE=ON` to count and time FK+CC SIMD calls. The default OFF build prints zero `cc_calls` and `cc_ms`. The [patch](patches/0001-profile-fkcc.patch) instruments edge validation and FCIT* sample checks at the pinned VAMP revision. One call is one SIMD batch invocation. The patch also records the initial AORRTC first-solution snapshot before optimization: the main CSV uses first-solution `elapsed_ms`, `iter`, `best_cost` and `collision_checks`; the profile sidecar covers the full optimization run, and metadata records first-solution collision counts/time and final time, iterations and cost. Capturing the initial AORRTC path itself is enabled only when `--check-path` is passed for diagnostic validation, not during normal timing runs. For an unsolved run, the main CSV records completion time and iterations with `best_cost=inf`.

Seed `N` initializes a deterministic VAMP XORShift stream with keys `N+2` and `N+0x9e3779b97f4a7c15`; it also seeds VAMP's `Distribution` (`mt19937`) used during AORRTC optimization. `--max-iterations` defaults to 5,000 and `--max-samples` to 100,000; both stop limits are independent and recorded in metadata. The same seed and settings are used for paired ON/OFF runs. The profiler overhead pilot can be repeated with:

```bash
python3 bonus/measure_overhead.py --off build-as19-off/bonus/imp_bonus_bench \
  --on build-as19-on/bonus/imp_bonus_bench --planner vamp_fcit --seeds 10
```

Build the ON and OFF binaries from the same source commit and Release flags. The script requires OFF to have zero collision counts and ON to count checks; matching outcomes must also agree on full-solve iterations and on both first and final costs. It reports the ratio of median ON/OFF times for paired seeds with the same solve outcome, separately for solved and unsolved runs. Timeout pairs and completed pairs with mismatched solve outcomes are counted separately and excluded from the medians, and completed pairs with mismatched workload metrics (full-solve iterations or first/final costs) are rejected with an error so none of these pairs enter the median calculation. Short cage timings are noisy. Earlier 10-seed pilots measured +13.9% and +0.224% for RRTC, with the latter's individual paired ratios spanning about −43% to +42%. These pilot numbers predate the seed and output-contract fixes and do not resolve the design's 10% threshold. An official AS16 `cc_fraction` requires a representative overhead measurement and, if that exceeds 10%, separate clock-cost calibration and correction. Current CSV values remain raw measurements.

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

Hàm nạp `imp_bonus::loadPandaProblem` được dùng trực tiếp trong chương trình chạy thí
nghiệm. Lưu ý bản biên dịch C++ (`BUILD_BONUS=ON`) tắt phần liên kết Python
(`VAMP_BUILD_PYTHON_BINDINGS=OFF`) và môi trường Docker `imp-dev:latest` không cài sẵn
gói Python `vamp`. Sau bước biên dịch và kiểm tra nhanh ở mục AS16 bên dưới, chạy bước
đối chiếu này từ thư mục gốc dự án trên máy hỗ trợ x86-64-v3 bằng môi trường Python sẵn
có đã cài gói `vamp` đúng phiên bản đã ghim cùng các thư viện phụ thuộc của công cụ
chuyển đổi gốc. Mỗi bài phải khớp ba kết quả (`start`, `goal`, đoạn thẳng), tổng cộng
45/45. Lệnh cuối đối chiếu nội dung 15 file vừa sinh với bộ bài toán chính thức.

```bash
set -eo pipefail
vamp_src=build-panda-on/_deps/vamp-src
(cd "$vamp_src" && python resources/problem_tar_to_pkl_json.py --robot panda)
parity=$(mktemp -d)
python bonus/convert_problems.py "$vamp_src/resources/panda/problems.json" \
  --out-dir "$parity/problems" --checker build-panda-on/bonus/imp_check_panda_problem \
  | tee "$parity/checks.txt"
diff -ru bonus/problems "$parity/problems"
```

## AS16 Panda experiments

Run the following Bash commands from the repository root in the team's Ubuntu 22.04 development environment on an x86-64-v3-compatible machine. From Bash on the host, start the existing dev image with `docker run --rm -it --hostname as16-bench --user "$(id -u):$(id -g)" -v "$PWD:/workspace" -w /workspace imp-dev:latest bash`. The tested Apple M4 MacBook AMD64 Docker guest supports compile checks only. Use fresh bonus build directories for this revision of the VAMP patch.

Execution order: build and tests -> smoke test -> AS20 parity check (see AS20 section above) -> pilot -> full experiments -> overhead measurement -> dataset handover.

```bash
set -e
for mode in on off; do
  cmake -S . -B "build-panda-$mode" -DCMAKE_BUILD_TYPE=Release -DBUILD_BONUS=ON \
    -DVAMP_CC_PROFILE="${mode^^}" -DIMP_BUILD_TESTS=ON -DIMP_USE_SYSTEM_GTEST=ON
  cmake --build "build-panda-$mode" --target imp_bonus_bench imp_check_panda_problem --parallel 2
  ctest --test-dir "build-panda-$mode" -R '^as19_' --output-on-failure --no-tests=error
done
python3 -B -m unittest discover -s bonus/tests -v
on=build-panda-on/bonus/imp_bonus_bench
for planner in vamp_fcit vamp_aorrtc vamp_rrtc; do
  timeout 10s "$on" --problem bonus/problems/table_pick_01.prob --planner "$planner" \
    --seed 0 --max-iterations 5000 --max-samples 100000 --check-path
done
```

The smoke command fails on an unsolved or invalid path. It checks the endpoints, joint bounds and edges after solving. Passing `--check-path` is what enables capturing the initial AORRTC path, so AORRTC validates both that saved first path and the returned optimized path. Keep these diagnostic validation runs separate from official benchmark timing runs, which do not pass `--check-path`. The batch uses AS19's seeded RNG, optimization settings and independent limits of 5,000 iterations and 100,000 samples. The official matrix uses seeds 0–49, one process at a time, with external deadlines of 10 s for table_pick and 100 s for bookshelf_small and cage.

```bash
bash scripts/reproduce_all.sh --bonus --dry-run
bash scripts/reproduce_all.sh --bonus --pilot
bash scripts/reproduce_all.sh --bonus
```

The pilot runs seed 0 on problem 01 of each environment for all three planners. Pilot and full outputs are under `build-panda-results/pilot/` and `build-panda-results/full/` respectively. To resume a full run, use `python3 -B bonus/run_experiments.py --binary build-panda-on/bonus/imp_bonus_bench --output build-panda-results`; append `--pilot` for the pilot. The binary path must resolve to the original `imp_bonus_bench` executable in its Release profiler-ON CMake build directory (`CMakeCache.txt` and `flags.make` with `-O3 -DNDEBUG` and `-DVAMP_CC_PROFILE=1` are required; standalone copied binaries are rejected, while `--dry-run` needs neither). Reuse the same checkout, settings and output directory on the same host. When recreating a container, use the same image, hostname and mount path. The runner records `MemTotal` (`ram`) in `manifest.json` as descriptive environment metadata, ignores `ram` fluctuations when checking resume compatibility, preserves the original `manifest.json` without overwriting it, compares the values and JSON types of all other provenance fields, validates completed runs and stops on incompatible data or operational errors. Each completed solve attempt publishes a directory `<problem>/<planner>/<seed>/` containing `status`, `run.csv`, `run.csv.profile.csv` and JSON `run.csv.meta`. An external timeout publishes only `status`, even if AORRTC may have found a solution before the process was killed. Unsolved and timeout outcomes both count toward the 2,250 entries in `inventory.csv`. Operational errors go to `errors.jsonl` for diagnosis and retry.

Measure profiler overhead separately on problem 01 from each environment, with ten paired seeds per planner as a representative subset. Use the two builds above from the same checkout. Preserve each measurement session in its own directory.

```bash
set -e
on=build-panda-on/bonus/imp_bonus_bench
off=build-panda-off/bonus/imp_bonus_bench
mkdir -p build-panda-results
out=$(mktemp -d build-panda-results/overhead.XXXXXX)
git rev-parse HEAD > "$out/revision.txt"
sha256sum "$off" "$on" > "$out/binaries.sha256"
for env in table_pick bookshelf_small cage; do
  for planner in vamp_fcit vamp_aorrtc vamp_rrtc; do
    python3 -B bonus/measure_overhead.py --problem "bonus/problems/${env}_01.prob" \
      --planner "$planner" --off "$off" --on "$on" --seeds 10 --max-iterations 5000 --max-samples 100000 \
      > "$out/${env}_${planner}.csv" 2> "$out/${env}_${planner}.log"
  done
done
```

Deliver the full run directory (including the manifest, inventory and per-run artifacts) and the overhead directory to Hoàng. The main CSV reports first-solution metrics. The profile sidecar reports full-solve timing including AORRTC optimization; recorded `cc_fraction` values remain raw measurements without clock-cost correction. The overhead logs report ratios of medians by outcome for matched pairs (excluding timeout pairs and mismatched-outcome pairs, and rejecting completed pairs with mismatched workload metrics) and flag overhead above 10%. A negative measured overhead percentage reflects run-to-run timing noise rather than the profiler improving runtime. If overhead exceeds 10%, retain raw measurements and measure clock-call cost separately on the same host before reporting a corrected collision fraction. The design leaves the calibration procedure and correction formula unspecified.
