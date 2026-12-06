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
| **Git commit** | `fec837d5a503553e10f2e711f7bebde9e2dfbd83` |
| **Binary SHA-256 (`imp_bench`)** | `a00fa75c13f19d0316a2855216aabf7e48c76a7413ee317c65fb76e6a76bbf88` |
| **Công cụ `perf`** | `/usr/lib/linux-tools-5.15.0-208/perf` (`perf version 5.15.225`) |
| **Cấu hình lấy mẫu (`perf record`)** | `-F 999` (999 Hz), `--call-graph fp`, yêu cầu `-e cycles` (trên kernel WSL2 sự kiện ghi nhận thực tế trong `perf.data` là `cpu-clock`) |
| **CPU / Kernel** | `Intel(R) Core(TM) Ultra 7 155H` / `6.6.87.2-microsoft-standard-WSL2` |

### Tóm tắt đầu ra & kích thước artifact

| Lớp / Scene | Dim | Thư mục kết quả | `perf.data` (bytes) | Số mẫu (`cpu-clock`) | `iter` | `nodes_expanded` | `collision_checks` | `best_cost` | `peak_memory_kb` |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| **C1 (`c1_b`)** | 2 | `c1_b_informed_rrt_star_seed0/` | 1,235,032 (~1.18 MiB) | 10,292 | 334,032 | 187,549 | 1,837,975 | 70.8316 | 30,148 |
| **C2 (`c2_w02`)** | 2 | `c2_w02_informed_rrt_star_seed0/` | 1,181,232 (~1.13 MiB) | 9,970 | 679,971 | 502,023 | 3,467,133 | 98.2164 | 61,320 |
| **C3 (`c3_4d_a`)** | 4 | `c3_4d_a_informed_rrt_star_seed0/` | 1,276,952 (~1.22 MiB) | 10,456 | 1,255,491 | 856,755 | 2,073,462 | 108.4283 | 135,116 |

---

## 2. Bảng tổng hợp các hàm tốn CPU nhất (`perf_report.txt`)

Các số liệu dưới đây trích nguyên văn từ hai phần của `perf_report.txt` (`--percent-limit 0.5`): **Self %** từ `Flat Profile (--no-children)` và **Inclusive % (Children)** từ `Call-Graph Profile (Children)`. Ký hiệu `< 0.5%` nghĩa là mục đó không vượt ngưỡng cắt `0.5%` trong bảng tương ứng.

### 2.1. C1 — `c1_b_informed_rrt_star_seed0` (`scenes/test/c1_b.scene`, 2D, 60 vật cản)

Nguồn: [perf_report.txt](c1_b_informed_rrt_star_seed0/perf_report.txt), [metadata.json](c1_b_informed_rrt_star_seed0/metadata.json)

| Symbol / Hàm | Shared Object | Self % | Inclusive % | Vai trò |
|---|---|---:|---:|---|
| `imp::KdTree<2>::nearRec` | `imp_bench` | 32.07% | 32.11% | Truy vấn lân cận bán kính `r_n` trong kd-tree |
| `__vdso_clock_gettime` | `[vdso]` | 21.66% | 21.67% | Đọc đồng hồ vDSO qua `clock_gettime` |
| `imp::RRTStar<2>::solve` | `imp_bench` | 14.11% | 98.37% | Vòng lặp chính RRT\* / Informed RRT\* |
| `imp::bench::detail::BenchmarkControl<2>::beforeValidation` | `imp_bench` | 13.94% | 37.65% | Kiểm tra ngân sách thời gian trước kiểm tra va chạm |
| `imp::KdTree<2>::nearestRec` | `imp_bench` | 3.21% | 3.22% | Tìm nút gần nhất `nearest(q)` trong kd-tree |
| `imp::Tree<2>::changeParent` | `imp_bench` | 3.05% | 3.11% | Đổi cha và lan truyền chi phí khi `Rewire` |
| `__hypotl_finite` | `libm.so.6` | 2.21% | 2.22% | `std::hypot` (`long double`) trong `CollisionChecker<2>::clearance` |
| `std::_Function_handler<bool (...), ...::{lambda#3}>::_M_invoke` | `imp_bench` | 1.65% | 1.82% | Callback gọi `CollisionChecker<2>::isMotionValid` (inlined) |
| `0x00000000001a0899` | `libc.so.6` | 0.92% | 0.92% | Địa chỉ nội bộ `libc.so.6` gọi từ `RRTStar<2>::solve` |
| `std::_Function_handler<double (...), ...::{lambda#5}>::_M_invoke` | `imp_bench` | 0.78% | 0.79% | Callback gọi `CollisionChecker<2>::clearance` (inlined) |
| `clock_gettime` | `libc.so.6` | 0.68% | 21.95% | Hàm bọc gọi `__vdso_clock_gettime` |
| `0x000000000009eb10` | `libstdc++.so.6.0.30` | 0.62% | 0.62% | Gọi từ `BenchmarkControl<2>::beforeValidation` |
| `hypotf64x` | `libm.so.6` | 0.60% | 0.60% | Tính `hypot` trong `pathMetrics` / `clearance` |
| `std::_Function_handler<time_point (), ...>::_M_invoke` | `imp_bench` | 0.56% | 0.56% | Wrapper hàm lấy thời gian `steady_clock::now` |
| `std::chrono::_V2::steady_clock::now` | `libstdc++.so.6.0.30` | 0.55% | 0.55% | Lấy mốc thời gian trong `beforeValidation` |
| `0x00000000001a08c5` | `libc.so.6` | 0.51% | 0.51% | Địa chỉ nội bộ `libc.so.6` |
| `imp::pathMetrics<2, ...>` (qua `BenchmarkControl<2>::report`) | `imp_bench` | < 0.5% (0.01% trong CG) | 3.63% | Đo `length`, `clearance`, `smoothness` mỗi 20 ms |
| `imp::KdTree<2>::insert` | `imp_bench` | < 0.5% (0.27% trong CG) | 0.66% | Chèn nút vào kd-tree (và `rebuild` định kỳ) |

### 2.2. C2 — `c2_w02_informed_rrt_star_seed0` (`scenes/test/c2_w02.scene`, 2D, hành lang hẹp `w = 2`)

Nguồn: [perf_report.txt](c2_w02_informed_rrt_star_seed0/perf_report.txt), [metadata.json](c2_w02_informed_rrt_star_seed0/metadata.json)

| Symbol / Hàm | Shared Object | Self % | Inclusive % | Vai trò |
|---|---|---:|---:|---|
| `imp::KdTree<2>::nearRec` | `imp_bench` | 33.25% | 33.25% | Truy vấn lân cận bán kính `r_n` trong kd-tree |
| `__vdso_clock_gettime` | `[vdso]` | 14.55% | 14.55% | Đọc đồng hồ vDSO qua `clock_gettime` |
| `imp::RRTStar<2>::solve` | `imp_bench` | 13.97% | 96.53% | Vòng lặp chính RRT\* / Informed RRT\* |
| `imp::bench::detail::BenchmarkControl<2>::beforeValidation` | `imp_bench` | 9.40% | 25.02% | Kiểm tra ngân sách thời gian trước kiểm tra va chạm |
| `imp::Tree<2>::changeParent` | `imp_bench` | 9.29% | 9.35% | Đổi cha và lan truyền chi phí khi `Rewire` |
| `imp::KdTree<2>::nearestRec` | `imp_bench` | 4.94% | 4.94% | Tìm nút gần nhất `nearest(q)` trong kd-tree |
| `0x00000000001a0899` | `libc.so.6` | 3.54% | 3.54% | Địa chỉ nội bộ `libc.so.6` gọi từ `RRTStar<2>::solve` |
| `0x00000000001a08c5` | `libc.so.6` | 2.68% | 2.68% | Địa chỉ nội bộ `libc.so.6` gọi từ `RRTStar<2>::solve` |
| `imp::KdTree<2>::insert` | `imp_bench` | 0.74% | 1.78% | Chèn nút vào kd-tree (kèm gọi `rebuild`/`build`) |
| `0x00000000001a08a6` | `libc.so.6` | 0.68% | 0.68% | Địa chỉ nội bộ `libc.so.6` gọi từ `RRTStar<2>::solve` |
| `std::__introselect<...KdTree<2>::build...>` | `imp_bench` | 0.64% | 0.66% | `std::nth_element` phân hoạch trung vị khi `KdTree<2>::build` |
| `clock_gettime` | `libc.so.6` | < 0.5% (0.49% trong CG) | 14.71% | Hàm bọc gọi `__vdso_clock_gettime` |
| `imp::KdTree<2>::build` | `imp_bench` | < 0.5% | 0.80% | Tái cân bằng cây kd-tree (`rebuild`) |
| `imp::HyperellipsoidSampler<2>::sample` (qua `{lambda#1}` `0.81%`) | `imp_bench` | < 0.5% (0.11% trong CG) | 0.64% | Lấy mẫu hyperellipsoid (`setCost` đã kích hoạt) |

*(Ghi chú: trong C2 chỉ có 2 vật cản hình hộp nên `CollisionChecker<2>::isMotionValid` và `pathMetrics`/`clearance` đều dưới ngưỡng `0.5%`.)*

### 2.3. C3 — `c3_4d_a_informed_rrt_star_seed0` (`scenes/test/c3_4d_a.scene`, 4D, 16 vật cản)

Nguồn: [perf_report.txt](c3_4d_a_informed_rrt_star_seed0/perf_report.txt), [metadata.json](c3_4d_a_informed_rrt_star_seed0/metadata.json)

| Symbol / Hàm | Shared Object | Self % | Inclusive % | Vai trò |
|---|---|---:|---:|---|
| `imp::KdTree<4>::nearestRec` | `imp_bench` | 41.91% | 41.92% | Tìm nút gần nhất `nearest(q)` trong kd-tree 4D |
| `imp::KdTree<4>::nearRec` | `imp_bench` | 25.45% | 25.46% | Truy vấn lân cận bán kính `r_n` trong kd-tree 4D |
| `imp::Tree<4>::changeParent` | `imp_bench` | 6.03% | 6.08% | Đổi cha và lan truyền chi phí khi `Rewire` |
| `imp::RRTStar<4>::solve` | `imp_bench` | 5.81% | 97.96% | Vòng lặp chính RRT\* / Informed RRT\* 4D |
| `__hypotl_finite` | `libm.so.6` | 2.83% | 2.83% | `std::hypot` (`long double`) trong `CollisionChecker<4>::clearance` |
| `0x00000000001a0899` | `libc.so.6` | 2.09% | 2.09% | Địa chỉ nội bộ `libc.so.6` gọi từ `RRTStar<4>::solve` |
| `std::_Function_handler<bool (...), ...::{lambda#3}>::_M_invoke` | `imp_bench` | 1.83% | 1.88% | Callback gọi `CollisionChecker<4>::isMotionValid` (inlined) |
| `std::__introselect<...KdTree<4>::build...>` | `imp_bench` | 1.33% | 1.44% | `std::nth_element` phân hoạch trung vị khi `KdTree<4>::build` |
| `0x00000000001a08c5` | `libc.so.6` | 1.33% | 1.33% | Địa chỉ nội bộ `libc.so.6` gọi từ `RRTStar<4>::solve` |
| `__vdso_clock_gettime` | `[vdso]` | 1.32% | 1.33% | Đọc đồng hồ vDSO qua `clock_gettime` |
| `std::_Function_handler<double (...), ...::{lambda#5}>::_M_invoke` | `imp_bench` | 0.84% | 0.84% | Callback gọi `CollisionChecker<4>::clearance` (inlined) |
| `hypotf64x` | `libm.so.6` | 0.84% | 0.84% | Tính `hypot` trong `pathMetrics` / `clearance` |
| `imp::KdTree<4>::insert` | `imp_bench` | 0.76% | 3.23% | Chèn nút vào kd-tree 4D (kèm `rebuild`/`build`) |
| `std::normal_distribution<double>::operator()` | `imp_bench` | 0.69% | 0.69% | Sinh tọa độ chuẩn cho `HyperellipsoidSampler<4>::sampleUnitBall` |
| `0xffffffffa50740db` | `[unknown]` `[k]` | 0.69% | 0.69% | Mẫu kernel (địa chỉ kernel bị giới hạn `kptr_restrict`) |
| `imp::bench::detail::BenchmarkControl<4>::beforeValidation` | `imp_bench` | 0.66% | 1.57% | Kiểm tra ngân sách thời gian trước kiểm tra va chạm |
| `imp::pathMetrics<4, ...>` (qua `BenchmarkControl<4>::report`) | `imp_bench` | < 0.5% (0.02% trong CG) | 4.58% | Đo `length`, `clearance`, `smoothness` mỗi 20 ms |
| `imp::HyperellipsoidSampler<4>::sample` (qua `{lambda#1}` `2.00%`) | `imp_bench` | < 0.5% (0.31% trong CG) | 1.82% | Lấy mẫu hyperellipsoid 4D (`sampleUnitBall` + phép quay Eigen) |
| `imp::KdTree<4>::build` | `imp_bench` | < 0.5% | 1.90% | Tái cân bằng cây kd-tree 4D (`rebuild`) |

---

## 3. Phân tích điểm nghẽn theo thành phần & sự dịch chuyển giữa C1, C2, C3

### 3.1. `KdTree` (`nearestRec`, `nearRec`, `insert` / `rebuild`) — Điểm nghẽn chi phối toàn cục
Tính theo các nhánh con rời nhau dưới `imp::RRTStar<D>::solve` (`nearRec + nearestRec + insert`), tổng thời gian dành cho `KdTree` tăng liên tục theo kích thước cây và số chiều:
- **C1 (`c1_b`)**: **35.99%** (`nearRec` 32.11% + `nearestRec` 3.22% + `insert` 0.66%), trên `187,549` nút.
- **C2 (`c2_w02`)**: **39.93%** (`nearRec` 33.24% + `nearestRec` 4.91% + `insert` 1.78%; tổng inclusive cả tiến trình 39.97%), trên `502,023` nút.
- **C3 (`c3_4d_a`)**: **70.59%** (`nearestRec` 41.91% + `nearRec` 25.46% + `insert` 3.22%; tổng inclusive 70.61%), trên `856,755` nút.

Sự dịch chuyển rõ rệt nhất nằm ở tương quan giữa `nearRec` và `nearestRec`:
- **Ở 2D (C1, C2)**, `nearestRec` chỉ chiếm **3.22%** (C1) và **4.94%** (C2) nhờ điều kiện cắt tỉa `diff * diff < best2` loại bỏ nhánh xa rất hiệu quả trong $\mathbb{R}^2$. Ngược lại, `nearRec` chiếm tới **32.11%** (C1) và **33.25%** (C2). Ở `c1_b`, `best_cost = 70.8316` tiệm cận rất sát `c_min = 70.0`, khiến `HyperellipsoidSampler` tập trung toàn bộ `187,549` nút vào một elip rất hẹp quanh đường tối ưu; mật độ nút cục bộ dày làm truy vấn `near(q, r_n)` trả về nhiều lân cận và phải duyệt nhiều nhánh con hơn. Ở `c2_w02`, đường đi phải vòng qua khe hẹp (`best_cost = 98.2164` so với `c_min = 90.0`), elip rộng hơn và số nút đạt `502,023` (gấp 2.68× C1), kéo theo chi phí `insert`/`build` tăng từ `0.66%` lên `1.78%` (`std::__introselect` đạt `0.64%` self).
- **Ở 4D (C3)**, hiện tượng **curse of dimensionality** khiến điều kiện cắt tỉa nhánh xa `diff * diff < best2` trong kd-tree suy giảm mạnh trên cây `856,755` nút: `KdTree<4>::nearestRec` vọt lên **41.91% self (41.92% inclusive)** — gấp ~13× tỷ trọng ở C1 và ~8.5× ở C2. Đồng thời, trong 4D tập nút trải trên thể tích siêu elip lớn hơn nhiều (`best_cost = 108.4283`, `c_min = 70.0`), số lân cận thực tế trong bán kính `r_n <= 2.0` thưa hơn nên `nearRec` giảm tỷ trọng tương đối xuống **25.45% self** (dù vẫn là điểm nóng thứ hai), còn chi phí tái cân bằng `insert`/`build` tăng lên **3.23% inclusive** (`std::__introselect` `1.33%` self).

### 3.2. `CollisionChecker` (`isMotionValid` và `clearance`) — Tỷ trọng nhỏ trong AABB 2D–4D
Trái với các bài toán động học phức tạp (như robot nhiều khớp), bộ kiểm tra va chạm AABB (`CollisionChecker<D>::isMotionValid` dùng slab test với early-out theo từng trục) có chi phí rất thấp khi biên dịch ở `-O3`:
- **C1 (`c1_b`, 60 hộp)**: với `1,837,975` lượt kiểm tra (`~5.50` check/vòng lặp), callback `isMotionValid` (`{lambda#3}`) chỉ chiếm **1.65% self (1.82% inclusive)**.
- **C2 (`c2_w02`, 2 hộp)**: dù có số lượt kiểm tra cao nhất (**3,467,133** check, `~5.10` check/vòng lặp), mỗi lần kiểm tra chỉ duyệt 2 hộp nên `{lambda#3}` nằm dưới ngưỡng `0.5%`.
- **C3 (`c3_4d_a`, 16 hộp)**: thực hiện `2,073,462` check trên `1,255,491` vòng lặp (`~1.65` check/vòng lặp, thấp hơn nhiều do ít lân cận `near` hơn), `{lambda#3}` chiếm **1.83% self (1.88% inclusive)**.
- Ngoài ra, `CollisionChecker<D>::clearance` (được `pathMetrics` gọi định kỳ mỗi `20 ms` với `clearance_step = 0.2`) chiếm **3.63% inclusive** ở C1 (qua `__hypotl_finite` 2.21%, `{lambda#5}` 0.78%, `hypotf64x` 0.60%) và **4.58% inclusive** ở C3 (`__hypotl_finite` 2.83%, `{lambda#5}` 0.84%, `hypotf64x` 0.84%) do `c3_4d_a` có đường đi dài (`108.43`) và 4 trục tính `std::hypot`, còn C2 chỉ có 2 hộp nên `< 0.5%`. Cần lưu ý `BenchmarkControl::report()` tạm dừng `PlanningClock` (`whilePaused`), nên phần `pathMetrics` không tiêu tốn vào ngân sách 10.000 ms lập kế hoạch nhưng vẫn được `perf` ghi nhận trên toàn tiến trình.

### 3.3. `Tree<D>::changeParent` — Bùng nổ ở môi trường khe hẹp (C2)
- Chi phí `Tree<D>::changeParent` tăng **~3×** từ **3.05% self (3.11% inclusive)** ở C1 lên **9.29% self (9.35% inclusive)** ở C2, và ở mức **6.03% self (6.08% inclusive)** ở C3.
- Trong `c2_w02`, khe hẹp làm cây phát triển tới `502,023` nút xung quanh bức tường ngăn và khe mở (`y in [69, 71]`). Khi các đường đi ngắn hơn qua khe được kết nối và tối ưu hóa dần quanh mép khe, thao tác `Rewire` liên tục đổi cha (`erase` trên vector `children_`) và chạy DFS cập nhật chi phí cây con (cấp phát `std::vector<int> stack{v}` cục bộ trong mỗi lần gọi `changeParent`). Ở C1, số nút ít hơn (187.549) nên cây con nhỏ hơn; ở C3, tuy tổng số nút lớn (856.755) nhưng số lân cận `near` mỗi bước thưa nên tần suất rewire thành công trên mỗi vòng lặp thấp hơn C2.

### 3.4. `HyperellipsoidSampler<D>::sample` — Chi phí tăng nhẹ theo chiều $D$
- Ở 2D, `HyperellipsoidSampler<2>::sample` chỉ chiếm `< 0.5%` ở C1 và **0.64% inclusive (0.11% self)** ở C2.
- Ở 4D (C3), `HyperellipsoidSampler<4>::sample` tăng lên **1.82% inclusive (0.31% self)** (gọi qua `_Function_handler` `2.00%`), trong đó riêng `std::normal_distribution<double>::operator()` trong `sampleUnitBall` chiếm **0.69% self** do mỗi mẫu cần 4 lần lấy mẫu Gaussian và phép nhân ma trận quay `4x4` trên 1,255,491 vòng lặp. Tuy tăng gấp ~3× so với C2, thành phần này vẫn rất nhỏ so với `KdTree<4>`.

### 3.5. Phát hiện phụ từ profiling: chi phí kiểm tra thời gian trong vòng lặp `Rewire`
Một quan sát đáng chú ý ở 2D là `BenchmarkControl<2>::beforeValidation` cùng `clock_gettime` / `__vdso_clock_gettime` chiếm tới **37.65% inclusive** ở C1 và **25.02% inclusive** ở C2, nhưng chỉ còn **1.57% inclusive** ở C3. Nguyên nhân nằm ở vòng lặp `Rewire` trong `include/imp/rrt_star.hpp`: lệnh `if (validation_stopped()) break;` (gọi `beforeValidation()` → `std::chrono::steady_clock::now()`) được gọi cho **mỗi ứng viên trong `near`** trước cả phép so sánh chi phí `cost + 1e-12 < tree.cost(candidate)`. Khi vùng lân cận `near` rất dày trong 2D (C1 và C2), số lần gọi `__vdso_clock_gettime` tăng vọt; ngược lại ở 4D (C3), tập `near` thưa nên chi phí kiểm tra đồng hồ gần như không đáng kể (`1.57%`). Đây là cơ hội tối ưu rõ rệt cho giai đoạn cải tiến (chỉ kiểm tra đồng hồ sau khi lọc chi phí hoặc kiểm tra theo chu kỳ).

---

## 4. Lệnh tái lập kết quả profiling

Từ thư mục gốc của repository trên môi trường Linux/WSL2 có `perf` và `kernel.perf_event_paranoid <= 0`:

```bash
bash scripts/profile.sh --suite --out-dir results/profiling --seed 0 --time-ms 10000
```
