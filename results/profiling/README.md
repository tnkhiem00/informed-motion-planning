# Báo cáo CPU Profiling — AS15 (C1 / C2 / C3)

Tài liệu này tổng hợp kết quả CPU profiling cho thuật toán `informed_rrt_star` trên ba lớp bài toán chuẩn của Phase 1: **C1** (`c1_b`, 2D nhiều vật cản), **C2** (`c2_w02`, 2D khe hẹp `w = 2`), và **C3** (`c3_4d_a`, 4D nhiều chiều).

## 1. Cấu hình môi trường & tham số thực nghiệm

Toàn bộ thông số được ghi tự động trong `metadata.json` của từng lần chạy:

| Hạng mục | Giá trị |
|---|---|
| **Planner** | `informed_rrt_star` |
| **Tham số AS14 (`scripts/as14_selected.py`)** | `eta = 2.0`, `gamma_factor = 1.1`, `goal_bias = 0.2`, `rewire = true`, `log_interval_ms = 20`, `clearance_step = 0.2` |
| **Seed / Ngân sách thời gian** | `seed = 0` (`run_id = 0`), `time_ms = 10000` (10 giây / scene) |
| **Cấu hình Build** | `Release`, cờ biên dịch `-O3 -DNDEBUG -g -fno-omit-frame-pointer` (GCC `11.4.0`), target `build-profile/imp_bench` |
| **Git commit (`metadata.json`)** | `a2994de66e88b5809796ba8ed7e32c1167f12f70` |
| **Binary SHA-256 (`imp_bench`)** | `a00fa75c13f19d0316a2855216aabf7e48c76a7413ee317c65fb76e6a76bbf88` |
| **Công cụ `perf`** | `/usr/lib/linux-tools-5.15.0-208/perf` (`perf version 5.15.225`) |
| **Cấu hình lấy mẫu (`perf record`)** | `-e cpu-clock` (tự động chọn từ `--event auto` khi kiểm tra `perf evlist` phát hiện `cycles` bị hạ cấp trên WSL2), `-F 999` (999 Hz), `--call-graph fp` |
| **CPU / Kernel** | `Intel(R) Core(TM) Ultra 7 155H` / `6.6.87.2-microsoft-standard-WSL2` |

### Tóm tắt đầu ra & kích thước artifact

| Lớp / Scene | Dim | Thư mục kết quả | `perf.data` (bytes) | Số mẫu (`cpu-clock`) | `iter` | `nodes_expanded` | `collision_checks` | `best_cost` | `peak_memory_kb` |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| **C1 (`c1_b`)** | 2 | `c1_b_informed_rrt_star_seed0/` | 1,220,804 (~1.16 MiB) | 10,185 | 300,239 | 168,539 | 1,642,794 | 70.8319 | 30,252 |
| **C2 (`c2_w02`)** | 2 | `c2_w02_informed_rrt_star_seed0/` | 1,169,056 (~1.11 MiB) | 9,889 | 578,316 | 426,902 | 2,953,552 | 98.2172 | 55,336 |
| **C3 (`c3_4d_a`)** | 4 | `c3_4d_a_informed_rrt_star_seed0/` | 1,246,664 (~1.19 MiB) | 10,158 | 1,182,166 | 807,141 | 1,889,174 | 108.4283 | 129,752 |

---

## 2. Bảng tổng hợp các hàm tốn CPU nhất (`perf_report.txt`)

Các số liệu dưới đây trích nguyên văn từ hai phần của `perf_report.txt` (`--percent-limit 0.5`): **Self %** từ `Flat Profile (--no-children)` và **Inclusive % (Children)** từ `Call-Graph Profile (Children)`. Ký hiệu `< 0.5%` nghĩa là mục đó không vượt ngưỡng cắt `0.5%` trong bảng tương ứng.

### 2.1. C1 — `c1_b_informed_rrt_star_seed0` (`scenes/test/c1_b.scene`, 2D, 60 vật cản)

Nguồn: [perf_report.txt](c1_b_informed_rrt_star_seed0/perf_report.txt), [metadata.json](c1_b_informed_rrt_star_seed0/metadata.json)

| Symbol / Hàm | Shared Object | Self % | Inclusive % | Vai trò |
|---|---|---:|---:|---|
| `imp::KdTree<2>::nearRec` | `imp_bench` | 32.95% | 32.96% | Truy vấn lân cận bán kính `r_n` trong kd-tree |
| `__vdso_clock_gettime` | `[vdso]` | 20.43% | 20.44% | Đọc đồng hồ vDSO qua `clock_gettime` |
| `imp::RRTStar<2>::solve` | `imp_bench` | 15.19% | 98.53% | Vòng lặp chính RRT\* / Informed RRT\* |
| `imp::bench::detail::BenchmarkControl<2>::beforeValidation` | `imp_bench` | 12.31% | 34.61% | Kiểm tra ngân sách thời gian trước kiểm tra va chạm |
| `imp::KdTree<2>::nearestRec` | `imp_bench` | 3.19% | 3.19% | Tìm nút gần nhất `nearest(q)` trong kd-tree |
| `imp::Tree<2>::changeParent` | `imp_bench` | 3.19% | 3.23% | Đổi cha và lan truyền chi phí khi `Rewire` |
| `__hypotl_finite` | `libm.so.6` | 2.30% | 2.31% | `std::hypot` (`long double`) trong `CollisionChecker<2>::clearance` |
| `std::_Function_handler<bool (...), ...::{lambda#3}>::_M_invoke` | `imp_bench` | 2.03% | 2.37% | Callback gọi `CollisionChecker<2>::isMotionValid` (inlined) |
| `std::_Function_handler<double (...), ...::{lambda#5}>::_M_invoke` | `imp_bench` | 0.92% | 0.92% | Callback gọi `CollisionChecker<2>::clearance` (inlined) |
| `0x00000000001a0899` | `libc.so.6` | 0.90% | 0.90% | Địa chỉ nội bộ `libc.so.6` gọi từ `RRTStar<2>::solve` |
| `clock_gettime` | `libc.so.6` | 0.86% | 20.98% | Hàm bọc gọi `__vdso_clock_gettime` |
| `std::_Function_handler<time_point (), ...>::_M_invoke` | `imp_bench` | 0.61% | 0.61% | Wrapper hàm lấy thời gian `steady_clock::now` |
| `hypotf64x` | `libm.so.6` | 0.60% | 0.60% | Tính `hypot` trong `pathMetrics` / `clearance` |
| `0x00000000001a08c5` | `libc.so.6` | 0.58% | 0.58% | Địa chỉ nội bộ `libc.so.6` |
| `0x000000000009eb10` | `libstdc++.so.6.0.30` | 0.53% | 0.53% | Gọi từ `BenchmarkControl<2>::beforeValidation` |
| `imp::pathMetrics<2, ...>` (qua `{lambda#6}` `4.06%`) | `imp_bench` | < 0.5% (0.01% trong CG) | 3.89% | Đo `length`, `clearance`, `smoothness` mỗi 20 ms |
| `imp::KdTree<2>::insert` | `imp_bench` | < 0.5% (0.23% trong CG) | 0.67% | Chèn nút vào kd-tree (và `rebuild` định kỳ) |

### 2.2. C2 — `c2_w02_informed_rrt_star_seed0` (`scenes/test/c2_w02.scene`, 2D, hành lang hẹp `w = 2`)

Nguồn: [perf_report.txt](c2_w02_informed_rrt_star_seed0/perf_report.txt), [metadata.json](c2_w02_informed_rrt_star_seed0/metadata.json)

| Symbol / Hàm | Shared Object | Self % | Inclusive % | Vai trò |
|---|---|---:|---:|---|
| `imp::KdTree<2>::nearRec` | `imp_bench` | 31.78% | 31.80% | Truy vấn lân cận bán kính `r_n` trong kd-tree |
| `imp::RRTStar<2>::solve` | `imp_bench` | 15.55% | 95.70% | Vòng lặp chính RRT\* / Informed RRT\* |
| `__vdso_clock_gettime` | `[vdso]` | 12.91% | 12.93% | Đọc đồng hồ vDSO qua `clock_gettime` |
| `imp::Tree<2>::changeParent` | `imp_bench` | 10.10% | 10.13% | Đổi cha và lan truyền chi phí khi `Rewire` |
| `imp::bench::detail::BenchmarkControl<2>::beforeValidation` | `imp_bench` | 8.31% | 22.47% | Kiểm tra ngân sách thời gian trước kiểm tra va chạm |
| `imp::KdTree<2>::nearestRec` | `imp_bench` | 5.15% | 5.15% | Tìm nút gần nhất `nearest(q)` trong kd-tree |
| `0x00000000001a0899` | `libc.so.6` | 3.97% | 3.97% | Địa chỉ nội bộ `libc.so.6` gọi từ `RRTStar<2>::solve` |
| `0x00000000001a08c5` | `libc.so.6` | 3.45% | 3.45% | Địa chỉ nội bộ `libc.so.6` gọi từ `RRTStar<2>::solve` |
| `0x00000000001a08a6` | `libc.so.6` | 1.21% | 1.21% | Địa chỉ nội bộ `libc.so.6` gọi từ `RRTStar<2>::solve` |
| `clock_gettime` | `libc.so.6` | 0.66% | 13.27% | Hàm bọc gọi `__vdso_clock_gettime` |
| `std::__introselect<...KdTree<2>::build...>` | `imp_bench` | 0.65% | 0.70% | `std::nth_element` phân hoạch trung vị khi `KdTree<2>::build` |
| `imp::KdTree<2>::insert` | `imp_bench` | 0.53% | 1.63% | Chèn nút vào kd-tree (kèm gọi `rebuild`/`build`) |
| `imp::KdTree<2>::build` | `imp_bench` | < 0.5% | 0.86% | Tái cân bằng cây kd-tree (`rebuild`) |
| `imp::HyperellipsoidSampler<2>::sample` (qua `{lambda#1}` `0.72%`) | `imp_bench` | < 0.5% (0.10% trong CG) | 0.55% | Lấy mẫu hyperellipsoid (`setCost` đã kích hoạt) |
| `imp::RRTStar<2>::solve(...)::{lambda()#6}::operator()` | `imp_bench` | < 0.5% (0.01% trong CG) | 0.53% | Ghi nhận log định kỳ / tính `pathMetrics` |

*(Ghi chú: trong C2 chỉ có 2 vật cản hình hộp nên `CollisionChecker<2>::isMotionValid` nằm dưới ngưỡng `0.5%`.)*

### 2.3. C3 — `c3_4d_a_informed_rrt_star_seed0` (`scenes/test/c3_4d_a.scene`, 4D, 16 vật cản)

Nguồn: [perf_report.txt](c3_4d_a_informed_rrt_star_seed0/perf_report.txt), [metadata.json](c3_4d_a_informed_rrt_star_seed0/metadata.json)

| Symbol / Hàm | Shared Object | Self % | Inclusive % | Vai trò |
|---|---|---:|---:|---|
| `imp::KdTree<4>::nearestRec` | `imp_bench` | 45.02% | 45.06% | Tìm nút gần nhất `nearest(q)` trong kd-tree 4D |
| `imp::KdTree<4>::nearRec` | `imp_bench` | 24.09% | 24.09% | Truy vấn lân cận bán kính `r_n` trong kd-tree 4D |
| `imp::RRTStar<4>::solve` | `imp_bench` | 5.82% | 97.95% | Vòng lặp chính RRT\* / Informed RRT\* 4D |
| `imp::Tree<4>::changeParent` | `imp_bench` | 5.36% | 5.40% | Đổi cha và lan truyền chi phí khi `Rewire` |
| `__hypotl_finite` | `libm.so.6` | 2.63% | 2.63% | `std::hypot` (`long double`) trong `CollisionChecker<4>::clearance` |
| `0x00000000001a0899` | `libc.so.6` | 1.74% | 1.74% | Địa chỉ nội bộ `libc.so.6` gọi từ `RRTStar<4>::solve` |
| `std::__introselect<...KdTree<4>::build...>` | `imp_bench` | 1.50% | 1.56% | `std::nth_element` phân hoạch trung vị khi `KdTree<4>::build` |
| `std::_Function_handler<bool (...), ...::{lambda#3}>::_M_invoke` | `imp_bench` | 1.47% | 1.53% | Callback gọi `CollisionChecker<4>::isMotionValid` (inlined) |
| `__vdso_clock_gettime` | `[vdso]` | 1.15% | 1.15% | Đọc đồng hồ vDSO qua `clock_gettime` |
| `0x00000000001a08c5` | `libc.so.6` | 1.11% | 1.11% | Địa chỉ nội bộ `libc.so.6` gọi từ `RRTStar<4>::solve` |
| `0xffffffffa50740db` | `[unknown]` `[k]` | 0.97% | 0.97% | Mẫu kernel (địa chỉ kernel bị giới hạn `kptr_restrict`) |
| `hypotf64x` | `libm.so.6` | 0.91% | 0.91% | Tính `hypot` trong `pathMetrics` / `clearance` |
| `std::_Function_handler<double (...), ...::{lambda#5}>::_M_invoke` | `imp_bench` | 0.84% | 0.84% | Callback gọi `CollisionChecker<4>::clearance` (inlined) |
| `imp::KdTree<4>::insert` | `imp_bench` | 0.63% | 3.58% | Chèn nút vào kd-tree 4D (kèm `rebuild`/`build`) |
| `imp::bench::detail::BenchmarkControl<4>::beforeValidation` | `imp_bench` | 0.51% | 1.37% | Kiểm tra ngân sách thời gian trước kiểm tra va chạm |
| `imp::pathMetrics<4, ...>` (qua `{lambda#6}` `5.01%`) | `imp_bench` | < 0.5% (0.02% trong CG) | 4.46% | Đo `length`, `clearance`, `smoothness` mỗi 20 ms |
| `imp::KdTree<4>::build` | `imp_bench` | < 0.5% | 2.22% | Tái cân bằng cây kd-tree 4D (`rebuild`) |
| `imp::HyperellipsoidSampler<4>::sample` (qua `{lambda#1}` `1.74%`) | `imp_bench` | < 0.5% (0.35% trong CG) | 1.55% | Lấy mẫu hyperellipsoid 4D (`sampleUnitBall` + phép quay Eigen) |

---

## 3. Phân tích điểm nghẽn theo thành phần & sự dịch chuyển giữa C1, C2, C3

### 3.1. `KdTree` (`nearestRec`, `nearRec`, `insert` / `rebuild`) — Điểm nghẽn chi phối toàn cục
Tính theo các nhánh con rời nhau dưới `imp::RRTStar<D>::solve` (`nearRec + nearestRec + insert`), tổng thời gian dành cho `KdTree` tăng liên tục theo kích thước cây và số chiều:
- **C1 (`c1_b`)**: **36.79%** (`nearRec` 32.95% + `nearestRec` 3.17% + `insert` 0.67%; tổng inclusive cả tiến trình 36.82%), trên `168,539` nút.
- **C2 (`c2_w02`)**: **38.57%** (`nearRec` 31.80% + `nearestRec` 5.14% + `insert` 1.63%; tổng inclusive 38.58%), trên `426,902` nút.
- **C3 (`c3_4d_a`)**: **72.72%** (`nearestRec` 45.06% + `nearRec` 24.08% + `insert` 3.58%; tổng inclusive 72.73%), trên `807,141` nút.

Sự dịch chuyển rõ rệt nhất nằm ở tương quan giữa `nearRec` và `nearestRec`:
- **Ở 2D (C1, C2)**, `nearestRec` chỉ chiếm **3.19%** (C1) và **5.15%** (C2) nhờ điều kiện cắt tỉa `diff * diff < best2` loại bỏ nhánh xa rất hiệu quả trong $\mathbb{R}^2$. Ngược lại, `nearRec` chiếm tới **32.95%** (C1) và **31.78%** (C2). Ở `c1_b`, `best_cost = 70.8319` tiệm cận rất sát `c_min = 70.0`, khiến `HyperellipsoidSampler` tập trung toàn bộ `168,539` nút vào một elip rất hẹp quanh đường tối ưu; mật độ nút cục bộ dày làm truy vấn `near(q, r_n)` trả về nhiều lân cận và phải duyệt nhiều nhánh con hơn. Ở `c2_w02`, đường đi phải vòng qua khe hẹp (`best_cost = 98.2172` so với `c_min = 90.0`), elip rộng hơn và số nút đạt `426,902` (gấp 2.53× C1), kéo theo chi phí `insert`/`build` tăng từ `0.67%` lên `1.63%` (`std::__introselect` đạt `0.65%` self).
- **Ở 4D (C3)**, hiện tượng **curse of dimensionality** khiến điều kiện cắt tỉa nhánh xa `diff * diff < best2` trong kd-tree suy giảm mạnh trên cây `807,141` nút: `KdTree<4>::nearestRec` vọt lên **45.02% self (45.06% inclusive)** — gấp ~14× tỷ trọng ở C1 và ~8.7× ở C2. Đồng thời, trong 4D tập nút trải trên thể tích siêu elip lớn hơn nhiều (`best_cost = 108.4283`, `c_min = 70.0`), số lân cận thực tế trong bán kính `r_n <= 2.0` thưa hơn nên `nearRec` giảm tỷ trọng tương đối xuống **24.09% self** (dù vẫn là điểm nóng thứ hai), còn chi phí tái cân bằng `insert`/`build` tăng lên **3.58% inclusive** (`build` `2.22%`, `std::__introselect` `1.50%` self).

### 3.2. `CollisionChecker` (`isMotionValid` và `clearance`) — Tỷ trọng nhỏ trong AABB 2D–4D
Trái với các bài toán động học phức tạp (như robot nhiều khớp), bộ kiểm tra va chạm AABB (`CollisionChecker<D>::isMotionValid` dùng slab test với early-out theo từng trục) có chi phí rất thấp khi biên dịch ở `-O3`:
- **C1 (`c1_b`, 60 hộp)**: với `1,642,794` lượt kiểm tra (`~5.47` check/vòng lặp), callback `isMotionValid` (`{lambda#3}`) chỉ chiếm **2.03% self (2.37% inclusive)**.
- **C2 (`c2_w02`, 2 hộp)**: dù có số lượt kiểm tra cao nhất (**2,953,552** check, `~5.11` check/vòng lặp), mỗi lần kiểm tra chỉ duyệt 2 hộp nên `{lambda#3}` nằm dưới ngưỡng `0.5%`.
- **C3 (`c3_4d_a`, 16 hộp)**: thực hiện `1,889,174` check trên `1,182,166` vòng lặp (`~1.60` check/vòng lặp, thấp hơn nhiều do ít lân cận `near` hơn), `{lambda#3}` chiếm **1.47% self (1.53% inclusive)**.
- Ngoài ra, `CollisionChecker<D>::clearance` (được `pathMetrics` gọi định kỳ mỗi `20 ms` với `clearance_step = 0.2`) chiếm **3.89% inclusive** ở C1 (qua `__hypotl_finite` 2.30%, `{lambda#5}` 0.92%, `hypotf64x` 0.60%) và **4.46% inclusive** ở C3 (`__hypotl_finite` 2.63%, `hypotf64x` 0.91%, `{lambda#5}` 0.84%) do `c3_4d_a` có đường đi dài (`108.43`) và 4 trục tính `std::hypot`, còn C2 chỉ có 2 hộp nên `{lambda#6}` tổng hợp chỉ đạt `0.53%` inclusive. Cần lưu ý `BenchmarkControl::report()` tạm dừng `PlanningClock` (`whilePaused`), nên phần `pathMetrics` không tiêu tốn vào ngân sách 10.000 ms lập kế hoạch nhưng vẫn được `perf` ghi nhận trên toàn tiến trình.

### 3.3. `Tree<D>::changeParent` — Bùng nổ ở môi trường khe hẹp (C2)
- Chi phí `Tree<D>::changeParent` tăng **~3.2×** từ **3.19% self (3.23% inclusive)** ở C1 lên **10.10% self (10.13% inclusive)** ở C2, và ở mức **5.36% self (5.40% inclusive)** ở C3.
- Trong `c2_w02`, khe hẹp làm cây phát triển tới `426,902` nút xung quanh bức tường ngăn và khe mở (`y in [69, 71]`). Khi các đường đi ngắn hơn qua khe được kết nối và tối ưu hóa dần quanh mép khe, thao tác `Rewire` liên tục đổi cha (`erase` trên vector `children_`) và chạy DFS cập nhật chi phí cây con (cấp phát `std::vector<int> stack{v}` cục bộ trong mỗi lần gọi `changeParent`). Ở C1, số nút ít hơn (`168,539`) nên cây con nhỏ hơn; ở C3, tuy tổng số nút lớn (`807,141`) nhưng số lân cận `near` mỗi bước thưa nên tần suất rewire thành công trên mỗi vòng lặp thấp hơn C2.

### 3.4. `HyperellipsoidSampler<D>::sample` — Chi phí tăng nhẹ theo chiều $D$
- Ở 2D, `HyperellipsoidSampler<2>::sample` chỉ chiếm `< 0.5%` ở C1 và **0.55% inclusive (0.10% self)** ở C2 (`{lambda#1}` `0.72%`).
- Ở 4D (C3), `HyperellipsoidSampler<4>::sample` tăng lên **1.55% inclusive (0.35% self)** (gọi qua `_Function_handler` `1.74%`), tức gấp gần ~3× so với C2 do `sampleUnitBall` sinh 4 biến chuẩn Gaussian và nhân ma trận quay `4x4` của Eigen trên `1,182,166` vòng lặp, nhưng vẫn rất nhỏ so với `KdTree<4>`.

### 3.5. Phát hiện phụ từ profiling: chi phí kiểm tra thời gian trong vòng lặp `Rewire`
Một quan sát đáng chú ý ở 2D là `BenchmarkControl<2>::beforeValidation` cùng `clock_gettime` / `__vdso_clock_gettime` chiếm tới **34.61% inclusive** ở C1 và **22.47% inclusive** ở C2, nhưng chỉ còn **1.37% inclusive** ở C3. Nguyên nhân nằm ở vòng lặp `Rewire` trong `include/imp/rrt_star.hpp`: lệnh `if (validation_stopped()) break;` (gọi `beforeValidation()` → `std::chrono::steady_clock::now()`) được gọi cho **mỗi ứng viên trong `near`** trước cả phép so sánh chi phí `cost + 1e-12 < tree.cost(candidate)`. Khi vùng lân cận `near` rất dày trong 2D (C1 và C2), số lần gọi `__vdso_clock_gettime` tăng vọt; ngược lại ở 4D (C3), tập `near` thưa nên chi phí kiểm tra đồng hồ gần như không đáng kể (`1.37%`). Đây là cơ hội tối ưu rõ rệt cho giai đoạn cải tiến (chỉ kiểm tra đồng hồ sau khi lọc chi phí hoặc kiểm tra theo chu kỳ).

---

## 4. Lệnh tái lập kết quả profiling

Từ thư mục gốc của repository trên môi trường Linux/WSL2 có `perf` và `kernel.perf_event_paranoid <= 0`:

```bash
bash scripts/profile.sh --suite --out-dir results/profiling --seed 0 --time-ms 10000
```
