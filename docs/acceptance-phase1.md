# Biên bản Nghiệm thu Phần I (§I.9) — AS15

## 1. Thông tin chung & Môi trường kiểm tra

| Hạng mục | Chi tiết |
|---|---|
| **Ngày nghiệm thu** | `2026-12-06` |
| **Người thực hiện** | Khiêm — AS15 |
| **Nhánh kiểm tra** | `p1/khiem/AS15-profiling-acceptance` |
| **Commit SHA đã kiểm tra** | `aadf43843cbcbc7dcf1d8f3ae5346b77415ce251` (`aadf438`, `source.dirty = false`; các file code/kết quả giữ nguyên từ commit này, Task 5 chỉ bổ sung biên bản nghiệm thu và mục `README.md`) |
| **Tham chiếu đặc tả** | Thiết kế Phần I [`§I.8` & `§I.9`](specifications/design/2026-11-17-part1-core-design.md#i9-nghiệm-thu-phần-i--0612), SRS `5.2.4`, `6.1` |
| **Kết quả tổng hợp (`--strict`)** | **`PASS` (5/5 tiêu chí §I.9 đạt)** |

### 1.1. Môi trường tái lập sạch (`/tmp/imp-as15-repro/results/env.txt`)

- **CPU:** `Intel(R) Core(TM) Ultra 7 155H`, kiến trúc `x86_64`, `22` CPU logic (`0-21`, `11` cores/socket, `2` threads/core, `1` socket, `L3 cache: 24 MiB`), `affinity_cpus: [0..21]`.
- **Bộ nhớ:** `MemTotal: 16173728 kB` (`docker_memory_bytes: 16561897472`), `MemAvailable: 14508236 kB` tại thời điểm ghi nhận.
- **Hệ điều hành & Container:**
  - Host: `Linux 6.6.87.2-microsoft-standard-WSL2` (`#1 SMP PREEMPT_DYNAMIC Thu Jun  5 18:30:46 UTC 2025`), hypervisor `Microsoft`.
  - Container (`in_docker: true`, hostname `as13-bench`): `Ubuntu 22.04.5 LTS` (`Jammy Jellyfish`), Docker `client=29.4.1` / `server=29.4.1`, `docker_cpus: 22`, image `imp-dev:latest` (`sha256:fd11b4df427caa9eab02294a4c26d73582173fa42f6e2e9386b265c567a18133`).
  - Giới hạn cgroup: `cpu.max = "max 100000"`, `cpuset.cpus.effective = "0-21"`, `memory.max = "max"`.
- **Toolchain & Thư viện:**
  - `cmake version 3.22.1`, `gcc (Ubuntu 11.4.0-1ubuntu1~22.04.3) 11.4.0` (`GNU 11.4.0`), `GNU ld (GNU Binutils for Ubuntu) 2.38`, `Python 3.10.12`.
  - Build: `CMAKE_BUILD_TYPE=Release`, `CXX_FLAGS = -O3 -DNDEBUG -Wall -Wextra -Wpedantic -std=c++17`.
  - Gói hệ thống: `libeigen3-dev 3.4.0-2ubuntu2`, `libompl-dev 1.5.2+ds1-1` (liên kết `libompl.so`, `libboost_serialization.so`, `libboost_filesystem.so`, `libboost_system.so`, `-lode`).
- **Provenance & Checksum (`results/env.txt`):**
  - Binary tái lập: `/workspace/build-as13-repro/imp_bench` (`sha256: fb3b25ae9073f77bc65af887d652d16c9597e3c46637b2c9a1df31ebf41184ee`).
  - Hash cấu hình: `scripts/as14_selected.py` (`d05608f521bd97348982b69a3424862b970a8f37aa0797f476dbed9703e31a17`), `scripts/experiments.py` (`3bc8748f8e796d03b8b8158c32a6339a393feb3efb7832e0fd67129893e58b9e`).

### 1.2. Môi trường CPU Profiling (`results/profiling/*/metadata.json`)

- **Host thực thi:** Native trên WSL2/Ubuntu (`Intel(R) Core(TM) Ultra 7 155H`, kernel `6.6.87.2-microsoft-standard-WSL2`), chạy tách biệt hoàn toàn với đợt đo benchmark tái lập.
- **Cấu hình build profiling:** `Release`, cờ `-O3 -DNDEBUG -g -fno-omit-frame-pointer` (GCC `11.4.0`), binary `build-profile/imp_bench` (`sha256: a00fa75c13f19d0316a2855216aabf7e48c76a7413ee317c65fb76e6a76bbf88`, biên dịch tại commit `a2994de66e88b5809796ba8ed7e32c1167f12f70` và giữ nguyên mã nguồn C++ tới `aadf438`).
- **Công cụ & Tham số `perf`:** `/usr/lib/linux-tools-5.15.0-208/perf` (`perf version 5.15.225`), `perf_event = cpu-clock` (tự chọn qua `--event auto` kèm kiểm tra `perf evlist` để phát hiện hạ cấp ngầm `cycles` trên WSL2), tần số `-F 999` (999 Hz), call-graph `--call-graph fp`.
- **Tham số thuật toán & phiên chạy (`metadata.json`):** `informed_rrt_star`, tham số AS14 từ `scripts/as14_selected.py` (`eta = 2.0`, `gamma_factor = 1.1`, `goal_bias = 0.2`, `rewire = true`, `log_interval_ms = 20`) kèm `clearance_step = 0.2`, `seed = 0`, `time_ms = 10000` (10 giây/scene).

---

## 2. Bảng nghiệm thu 5 tiêu chí §I.9

Toàn bộ 5 tiêu chí được kiểm tra tự động bằng `scripts/verify_phase1.py --strict` và đối chiếu trực tiếp với log chạy thật:

| Tiêu chí §I.9 | Trạng thái | Bằng chứng cụ thể |
|---|---|---|
| **1. Kiểm thử §I.8 & Chốt tham số AS14** (`Tests & AS14`) | **PASS** | • [`scripts/as14_selected.py`](../scripts/as14_selected.py) có `STATUS == 'selected'` (`eta=2.0`, `gamma_factor=1.1`, `goal_bias=0.2`, `rewire=True`, `log_interval_ms=20`; budget `2000 ms` cho 2D và `5000 ms` cho 3D/4D).<br>• Đủ 3 bảng tuning AS14 tại `results/tables/`: `as14_tuning.csv` (`840` dòng), `as14_summary.csv` (`140` dòng), `as14_scene_summary.csv` (`168` dòng).<br>• **CTest (`build-as13-repro`):** **238/238** test đạt (`0` failed; đủ 5 suite `KdTree`, `Collision`, `Sampler`, `Tree`, `RRTStar`; `2.94s` trong `reproduce_all.sh --full`, `2.48s` khi chạy `ctest` độc lập trong Docker).<br>• **Python unit tests (6 bộ, 74/74 test đạt):** `tests/test_tune_as14.py` (`6/6`, `0.020s`), `analysis/tests` (`20/20`, `2.704s`), `tests/test_run_experiments.py` (`12/12`, `0.649s`), `tests/test_as13_workflow.py` (`17/17`, `0.353s`), `tests/test_profile.py` (`10/10`), `tests/test_verify_phase1.py` (`9/9`). |
| **2. Bộ dữ liệu AS13 & Đủ 50 run/instance** (`AS13 Dataset & 50 runs/instance`) | **PASS** | • [`results/datasets/SHA256SUMS`](../results/datasets/SHA256SUMS) hợp lệ (`1` checksum entry SHA-256 `fc3fdbb2...` cho `as13-official-data-ff25a8e.tar.gz`).<br>• [`results/tables/as11_runs.csv`](../results/tables/as11_runs.csv) đủ **2,150/2,150** run (**1,800** main = 3 planner × 12 scene × 50 seed + **350** ablation OFAT = 7 cấu hình × 50 seed trên `c1_b`; `50` seed/instance). |
| **3. Bảng tổng hợp, Đồ thị & Kiểm định p-value AS11** (`AS11 Tables, Figures & p-values`) | **PASS** | • Đủ 8 file bảng AS11 tại `results/tables/`: `as11_runs.csv` (`2,150` dòng), `as11_summary.csv` (`43` dòng), `as11_summary.tex` (`14,018` bytes trên repo; `13,845` bytes trên `/tmp/imp-as15-repro`), `as11_optimality_gap.csv` (`31` dòng), `as11_optimality_gap.tex` (`3,395` bytes trên repo; `3,397` bytes trên `/tmp/imp-as15-repro`), `as11_time_series.csv` (`4,343` dòng), `as11_mann_whitney.csv` (**114** dòng = `72` main + `42` ablation, toàn bộ `p_value` hữu hạn trong `[0, 1]`), `as11_mann_whitney.tex` (`12,041` bytes trên repo; `11,998` bytes trên `/tmp/imp-as15-repro`).<br>• Đủ **34/34** PDF đồ thị (`> 0` bytes) trong `results/figures/` (`12` `*_cost_time.pdf`, `12` `*_success_time.pdf`, `8` `*_gap.pdf` 2D, `runtime_loglog.pdf`, `c1_b_ablation.pdf`). |
| **4. Animation AS12 & CPU Profiling AS15** (`AS12 Animation & AS15 Profiling`) | **PASS** | • **AS12 demo (`make_demo_videos.sh` trong `/tmp/imp-as15-repro`, `159s` / `2m 39s`, exit `0`):** đủ 4 artifact cho C1 và C2 tại `/tmp/imp-as15-repro/results/videos/`: `c1_a_informed_seed7.mp4` (`1,470,812` bytes, `650` frames, `28,870` events), `c1_a_informed_seed7.png` (`665,176` bytes), `c2_w06_informed_seed7.mp4` (`2,126,772` bytes, `658` frames, `42,433` events), `c2_w06_informed_seed7.png` (`952,836` bytes).<br>• **AS15 CPU Profiling (`results/profiling/`, `perf_event=cpu-clock`, `999` Hz, `fp`):** có báo cáo [`results/profiling/README.md`](../results/profiling/README.md) và 3 bộ profile C1/C2/C3:<br>  – `c1_b_informed_rrt_star_seed0/`: `perf.data = 1,220,804` bytes (`10,185` mẫu), `perf_report.txt` (`52,337` bytes), `metadata.json` (`2,206` bytes)<br>  – `c2_w02_informed_rrt_star_seed0/`: `perf.data = 1,169,056` bytes (`9,889` mẫu), `perf_report.txt` (`43,314` bytes), `metadata.json` (`2,215` bytes)<br>  – `c3_4d_a_informed_rrt_star_seed0/`: `perf.data = 1,246,664` bytes (`10,158` mẫu), `perf_report.txt` (`97,265` bytes), `metadata.json` (`2,223` bytes) |
| **5. Tái lập sạch trên `/tmp/imp-as15-repro`** (`Clean-clone Reproducibility`) | **PASS** | • Clone sạch nhánh `p1/khiem/AS15-profiling-acceptance` tại commit `aadf438` vào `/tmp/imp-as15-repro`; `docker compose build dev` (`3.5s`, exit `0`).<br>• Chạy trọn bộ `bash scripts/reproduce_all.sh --full`: thời gian **4,830s (`1h 20m 30s`)**, exit `0` (`2026-12-06T05:15:08Z` → `2026-12-06T06:35:38Z`); bước `scripts/run_experiments.py --verify` ghi nhận `completed=2150`, `outcomes={'solved': 2150}`.<br>• Đầu ra tại `/tmp/imp-as15-repro`: `as13_manifest.json` (`mode=full`, `2,150/2,150` runs), `results/env.txt` JSON hợp lệ, `results/optimal.csv` phủ đủ `8/8` scene 2D, `as11_runs.csv` (`2,150` runs), đủ 8 file bảng AS11 (`114` `p_value` hữu hạn) và `34/34` PDF đồ thị.<br>• Lệnh `scripts/verify_phase1.py ... --strict` cho `Overall: PASS` (`5/5` tiêu chí `PASS`, exit `0`). |

---

## 3. Tóm tắt các hàm tốn CPU nhất (C1 / C2 / C3)

Số liệu dưới đây trích từ báo cáo profiling chi tiết [`results/profiling/README.md`](../results/profiling/README.md) cho thuật toán `informed_rrt_star` (`seed=0`, `time_ms=10000`, `perf_event=cpu-clock`, `-F 999`, `--call-graph fp`).

### 3.1. Tổng quan theo lớp bài toán

| Lớp / Scene | Số chiều | Số vật cản | `iter` | `nodes_expanded` | `collision_checks` | `best_cost` | `peak_memory_kb` | Nhóm `KdTree` dưới `solve` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **C1 (`c1_b`)** | 2D | 60 | 300,239 | 168,539 | 1,642,794 | 70.8319 | 30,252 | **36.79%** |
| **C2 (`c2_w02`)** | 2D | 2 (khe hẹp `w=2`) | 578,316 | 426,902 | 2,953,552 | 98.2172 | 55,336 | **38.57%** |
| **C3 (`c3_4d_a`)** | 4D | 16 | 1,182,166 | 807,141 | 1,889,174 | 108.4283 | 129,752 | **72.72%** |

### 3.2. Các hàm nóng tiêu biểu theo từng lớp (`perf_report.txt`)

- **C1 (`c1_b_informed_rrt_star_seed0`):**
  - `imp::KdTree<2>::nearRec`: **32.95%** self (**32.96%** inclusive) — truy vấn lân cận bán kính `r_n` chi phối khi cây `168,539` nút tập trung dày trong elip hẹp quanh `c_min = 70.0`.
  - `__vdso_clock_gettime` (`[vdso]`): **20.43%** self (**20.44%** inclusive), nằm trong nhánh `BenchmarkControl<2>::beforeValidation` (**12.31%** self / **34.61%** inclusive) và `clock_gettime` (`libc.so.6`, **0.86%** self / **20.98%** inclusive).
  - `imp::RRTStar<2>::solve`: **15.19%** self (**98.53%** inclusive).
  - `imp::KdTree<2>::nearestRec`: **3.19%** self (**3.19%** inclusive); `imp::Tree<2>::changeParent`: **3.19%** self (**3.23%** inclusive).
  - `imp::pathMetrics<2, ...>`: **3.89%** inclusive (`__hypotl_finite` **2.30%** self, `{lambda#5}` `clearance` **0.92%** self, `hypotf64x` **0.60%** self).
  - `CollisionChecker<2>::isMotionValid` (`{lambda#3}`): **2.03%** self (**2.37%** inclusive).
- **C2 (`c2_w02_informed_rrt_star_seed0`):**
  - `imp::KdTree<2>::nearRec`: **31.78%** self (**31.80%** inclusive); `imp::KdTree<2>::nearestRec`: **5.15%** self (**5.15%** inclusive); `imp::KdTree<2>::insert`: **0.53%** self (**1.63%** inclusive, trong đó `build` **0.86%** inclusive và `std::__introselect` **0.65%** self).
  - `imp::RRTStar<2>::solve`: **15.55%** self (**95.70%** inclusive).
  - `__vdso_clock_gettime` (`[vdso]`): **12.91%** self (**12.93%** inclusive), gắn với `BenchmarkControl<2>::beforeValidation` (**8.31%** self / **22.47%** inclusive).
  - `imp::Tree<2>::changeParent`: **10.10%** self (**10.13%** inclusive) — tăng **~3.2×** so với C1 do thao tác `Rewire` liên tục đổi cha và lan truyền chi phí cây con qua khe hẹp trên cây `426,902` nút.
  - `imp::HyperellipsoidSampler<2>::sample`: **0.55%** inclusive (`0.10%` self trong call-graph, qua `{lambda#1}` **0.72%**). `CollisionChecker<2>::isMotionValid` dưới ngưỡng cắt `0.5%` vì chỉ có 2 vật cản.
- **C3 (`c3_4d_a_informed_rrt_star_seed0`):**
  - `imp::KdTree<4>::nearestRec`: **45.02%** self (**45.06%** inclusive) — điểm nghẽn số 1, tăng ~14× tỷ trọng so với C1 và ~8.7× so với C2 do hiệu ứng *curse of dimensionality* làm giảm hiệu quả cắt tỉa nhánh xa trên cây `807,141` nút 4D.
  - `imp::KdTree<4>::nearRec`: **24.09%** self (**24.09%** inclusive).
  - `imp::RRTStar<4>::solve`: **5.82%** self (**97.95%** inclusive).
  - `imp::Tree<4>::changeParent`: **5.36%** self (**5.40%** inclusive).
  - `imp::KdTree<4>::insert`: **0.63%** self (**3.58%** inclusive; `build` **2.22%** inclusive, `std::__introselect` **1.50%** self / **1.56%** inclusive).
  - `imp::pathMetrics<4, ...>`: **4.46%** inclusive (`__hypotl_finite` **2.63%** self, `hypotf64x` **0.91%** self, `{lambda#5}` `clearance` **0.84%** self).
  - `CollisionChecker<4>::isMotionValid` (`{lambda#3}`): **1.47%** self (**1.53%** inclusive); `imp::HyperellipsoidSampler<4>::sample`: **1.55%** inclusive (`0.35%` self trong call-graph, qua `{lambda#1}` **1.74%**); `BenchmarkControl<4>::beforeValidation`: **0.51%** self (**1.37%** inclusive).

### 3.3. Nhận xét điểm nghẽn & gợi ý tối ưu sau nghiệm thu

1. **`KdTree` chi phối toàn cục (`36.79%` → `38.57%` → `72.72%`):** Ở 2D, mật độ nút cục bộ quanh đường tối ưu đẩy chi phí sang `nearRec`; lên 4D, *curse of dimensionality* đẩy `nearestRec` lên `45.02%` self.
2. **Tái cấu trúc cây trong khe hẹp (`Tree<2>::changeParent`):** Đạt `10.10%` self ở C2 do gọi `erase` trên vector `children_` và cấp phát vector `stack` cục bộ ở mỗi lần `Rewire`.
3. **Kiểm tra va chạm AABB có tỷ trọng nhỏ (`< 0.5%`–`2.03%` self):** Slab test biên dịch `-O3` rất nhẹ trên 2D–4D.
4. **Cơ hội tối ưu rõ rệt ở `Rewire` (`BenchmarkControl::beforeValidation`):** Chiếm `34.61%` inclusive ở C1 và `22.47%` inclusive ở C2 vì gọi `std::chrono::steady_clock::now()` cho mọi ứng viên `near` trước phép lọc chi phí `cost + 1e-12 < tree.cost(candidate)`.

Chi tiết đầy đủ và lệnh tái lập profiling xem tại [`results/profiling/README.md`](../results/profiling/README.md).

---

## 4. Ghi nhận lỗi phát hiện & Hạng mục cần theo dõi

**Không có lỗi chặn nghiệm thu.**

Các lưu ý kỹ thuật đã được xử lý triệt để hoặc cần theo dõi khi vận hành lại trên máy khác:

1. **Hạ cấp ngầm sự kiện `perf` trên WSL2 (đã xử lý ở commit `aadf438`):** Trên kernel WSL2 `6.6.87.2-microsoft-standard-WSL2` với `perf 5.15.225`, lệnh `perf record -e cycles` thoát mã `0` nhưng tự động ghi sự kiện `cpu-clock` vào `perf.data`. Đã bổ sung kiểm tra `perf evlist -i` vào `resolve_event()` trong [`scripts/profile.sh`](../scripts/profile.sh), thêm test mô phỏng vào [`tests/test_profile.py`](../tests/test_profile.py), và ghi lại toàn bộ 3 profile với `perf_event = cpu-clock` khớp hoàn toàn giữa `metadata.json` và `perf_report.txt`.
2. **Phụ thuộc thư viện Boost khi build profiling native ngoài Docker:** Trên Ubuntu 22.04 cài trực tiếp, `libompl-dev` yêu cầu các thư viện phát triển `libboost-serialization-dev`, `libboost-filesystem-dev`, `libboost-system-dev` để liên kết `build-profile/imp_bench` (đã ghi rõ trong [`docs/setup.md`](setup.md)).
3. **Một số symbol kernel/libc dạng địa chỉ thô trong `perf_report.txt`:** Một phần nhỏ mẫu kernel (`[unknown] [k]`, tối đa `0.97%` ở C3) và địa chỉ nội bộ `libc.so.6` (`0x1a0899`, `0x1a08c5`, `0x1a08a6`) chưa giải tên do `kptr_restrict` trên WSL2 và thiếu `libc6-dbg`; toàn bộ hàm C++ trong `imp_bench` đều được demangle đầy đủ.
4. **Dữ liệu AS13 và video AS12 không lưu trực tiếp trên Git:** Theo quy ước repo, `results/raw/` và `results/videos/` nằm ngoài lịch sử Git (dữ liệu AS13 phân phối qua GitHub Release kèm `results/datasets/SHA256SUMS`). Khi chạy `scripts/verify_phase1.py --strict`, cần sinh video qua `scripts/make_demo_videos.sh` (hoặc truyền `--videos-dir`) và truyền `--repro-dir` trỏ tới bản tái lập sạch.
5. **Metadata profiling ghi commit trước khi cập nhật `metadata.json`:** Trường `git_commit` trong 3 file `metadata.json` ghi `a2994de66e88b5809796ba8ed7e32c1167f12f70` (commit ngay trước `aadf438` khi `imp_bench` được build lại để làm mới profile); `binary_sha256` (`a00fa75c...`) và mã nguồn C++ không thay đổi tới `aadf438`.

---

## 5. Kết luận nghiệm thu Phần I & Điều kiện mở PR

- **Kết luận:** Toàn bộ **5/5 tiêu chí §I.9** đều đạt trạng thái **`PASS`** dưới chế độ kiểm tra nghiêm ngặt (`--strict`), gồm đầy đủ `238/238` CTest, `74/74` Python unit test (6 bộ), `2,150/2,150` run thực nghiệm & ablation (`50` seed/instance), `34/34` đồ thị PDF, các bảng CSV/TeX kèm `114` kiểm định Mann–Whitney U (`p_value` hữu hạn), video/ảnh demo AS12 cho C1/C2, 3 hồ sơ CPU profiling C1/C2/C3 kèm phân tích điểm nghẽn, và kết quả tái lập sạch toàn phần trong `1h 20m 30s` trên `/tmp/imp-as15-repro`.
- **Điều kiện bàn giao & bước tiếp theo:**
  1. Mở Pull Request từ nhánh `p1/khiem/AS15-profiling-acceptance` vào `phase1-core` (bắt buộc **≥ 1 review phê duyệt**; không push trực tiếp vào `phase1-core` hoặc `main`).
  2. Sau khi AS15 được merge vào `phase1-core` và mọi kiểm tra trên `phase1-core` đều xanh, thực hiện **merge `phase1-core` → `main`** để chốt mốc nghiệm thu Phần I (`06/12`).
  3. Mở khoá triển khai Phần II (mở rộng FCIT\*/Panda/VAMP từ bản đã nghiệm thu theo [`docs/specifications/design/2026-11-17-part2-bonus-design.md`](specifications/design/2026-11-17-part2-bonus-design.md)).
