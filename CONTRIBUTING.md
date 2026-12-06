# Hướng dẫn đóng góp

Đọc trước khi tạo file hay mở PR. Chi tiết interface nằm trong thiết kế Phần I (`docs/specifications/design/2026-11-17-part1-core-design.md`, gọi tắt là §I.x); quy tắc nhóm nằm trong master plan (`docs/specifications/plans/2026-11-18-master-plan.md`). Cài môi trường: [docs/setup.md](docs/setup.md).

## 1. File nào ở đâu, ai giữ

Mỗi file có **một chủ**. Sửa file của người khác → báo chủ file trước. Chủ file theo bảng tracking.

### C++ — `include/imp/` (header-only, template theo `D`)

| File | Nội dung | Task | Chủ |
|---|---|---|---|
| `types.hpp` | `State<D>`, `Box<D>`, `kInf`, `distance()` | AS01 | Vương |
| `scene.hpp` | `Scene<D>`, đọc file `.scene`, `readSceneDim()` (§I.3) | AS01 | Vương |
| `collision_checker.hpp` | `CollisionChecker<D>`: `isValid`, `isMotionValid`, `clearance`, bộ đếm (§I.4.1) | AS02 | Bảo |
| `kdtree.hpp` | `KdTree<D>`: `insert`, `nearest`, `near`, rebuild (§I.4.2) | AS03 | Khiêm |
| `tree.hpp` | `Tree<D>`: cha–con, `changeParent` lan truyền cost (§I.4.3) | AS10 | Khiêm |
| `sampler.hpp` | `UniformSampler`, `HyperellipsoidSampler` (§I.4.4) | AS08 | Vương |
| `rrt_star.hpp` | `RRTStar<D>` cho cả RRT\* và Informed RRT\* (§I.4.5) | AS06 | Long |
| `path_metrics.hpp` | độ dài, clearance, smoothness | AS06 | Long |
| `csv_logger.hpp` | ghi CSV + `.meta` (§I.5) | AS05 | Bảo |

### C++ — `src/` (chương trình chạy)

| File | Executable | Task | Chủ |
|---|---|---|---|
| `bench_main.cpp` | `imp_bench`: 1 run (planner, scene, seed) → 1 CSV, `--dump-tree` | AS05 | Bảo |
| `ompl_rrtconnect.cpp` | baseline OMPL, dùng chung `CollisionChecker` | AS09 | Bảo |
| `optimal_main.cpp` | `imp_optimal`: c\* bằng visibility graph + Dijkstra (2D) | AS07 | Hoàng |

### Test — `tests/`

| Đường dẫn | Nội dung | Chủ |
|---|---|---|
| `tests/test_<module>.cpp` | GoogleTest cho `include/imp/<module>.hpp` (danh sách ca test: §I.8) | chủ module |
| `tests/data/` | scene nhỏ viết tay cho test | ai cần thì thêm |

### Python, dữ liệu, tài liệu

| Đường dẫn | Nội dung | Task | Chủ |
|---|---|---|---|
| `scripts/gen_scenes.py`, `scenes/{tune,test}/*.scene` | sinh 3 lớp bài toán, **commit file sinh ra** | AS04 | Hoàng |
| `scripts/run_experiments.py`, `experiments.py`, `env_info.sh`, `reproduce_all.sh` | chạy hàng loạt, tái lập 1 lệnh | AS13 | Bảo |
| `scripts/profile.sh` | profiling `perf` | AS15 | Khiêm |
| `analysis/load.py`, `stats.py`, `plots.py`, `planner_arena.py` | thống kê, đồ thị (§I.7) | AS11 | Hoàng |
| `analysis/animate.py` | dump cây → mp4 | AS12 | Vương |
| `analysis/requirements.txt` | gói Python (đổi → mọi người `docker compose build` lại) | — | báo nhóm khi sửa |
| `results/raw/` | CSV thô — **không commit** (đã gitignore) | — | — |
| `results/figures/`, `results/tables/`, `results/profiling/` | hình, bảng, profile **đã chốt** — commit | — | người sinh ra |
| `report/` | LaTeX; mỗi người viết `report/sections/<tên>.tex` | AS17 (khung) | Khiêm |
| `bonus/` | Phần II — **Phần I không được include** từ đây | AS16/19/20 | Bảo/Long/Hoàng |
| `docs/` | SRS, thiết kế, kế hoạch, hướng dẫn | — | — |

## 2. Thêm một module C++

1. Tạo `include/imp/<module>.hpp`:
   ```cpp
   #pragma once
   #include "imp/types.hpp"

   namespace imp {
   template <int D>
   class KdTree { /* ... */ };
   }  // namespace imp
   ```
2. Tạo `tests/test_<module>.cpp` — **không cần sửa CMake**, file `test_*.cpp` được tự nhận:
   ```cpp
   #include "imp/<module>.hpp"
   #include <gtest/gtest.h>

   TEST(KdTree, MatchesBruteForce) { /* ... */ }
   ```
   Cần file mẫu: đặt vào `tests/data/` và đọc bằng `IMP_TEST_DATA_DIR "/ten_file.scene"`.
3. Build và test:
   ```bash
   cmake --build build-docker && ctest --test-dir build-docker --output-on-failure
   ```

Module của người khác chưa xong? Viết bản tạm ngay trong file test của mình (ví dụ một `CollisionChecker` giả), đừng chờ.

## 3. Thêm một executable

Thêm vào mục `Executables (src/)` trong `CMakeLists.txt`, **chỉ thêm dòng của mình**:

```cmake
add_executable(imp_bench src/bench_main.cpp)
target_link_libraries(imp_bench PRIVATE imp)
```

Cần OMPL (1.5.2 không có target `ompl::ompl`, dùng biến):

```cmake
find_package(ompl REQUIRED)
target_include_directories(<target> PRIVATE ${OMPL_INCLUDE_DIRS})
target_link_libraries(<target> PRIVATE imp ${OMPL_LIBRARIES})
```

## 4. Quy ước code

* C++17, namespace `imp`, mọi module template theo `D` (`State<D> = Eigen::Matrix<double, D, 1>`).
* Lỗi đầu vào (file sai, tham số sai) → ném exception có thông điệp rõ; `main` bắt và thoát với mã ≠ 0.
* Mọi ngẫu nhiên của một run đi qua **một** `std::mt19937_64` seed từ `--seed` (§I.4.4).
* Build không có warning (`-Wall -Wextra -Wpedantic` đã bật sẵn).
* Interface trong thiết kế (tên hàm, kiểu, định dạng scene/CSV/dump) là **hợp đồng chung** — muốn đổi phải báo người dùng nó.

## 5. Branch, commit, PR

* **Tên branch**: `p1/<tên>/<ASxx>-<tên-ngắn>`, tạo từ `phase1-core`. Tên viết thường không dấu: `khiem`, `vuong`, `long`, `bao`, `hoang`; phần tên ngắn nối bằng `-`. Ví dụ `p1/long/AS06-rrt-star`. Phase 2 dùng `p2/…` từ `phase2-extension`.
* **Commit** bằng tài khoản Git cá nhân (điểm đóng góp tính theo lịch sử commit). Message ngắn, có mã task: `feat(AS03): kd-tree nearest/near + rebuild`.
* **Trước khi mở PR**: `git pull --rebase origin phase1-core`, tự xử lý conflict; `ctest` xanh.
* **PR** vào `phase1-core`; tiêu đề có `ASxx`; cần **≥ 1 người khác review** mới merge. Không push thẳng vào `phase1-core`, `phase2-extension`, `main`.
* **File dùng chung** (`CMakeLists.txt`, `types.hpp`, `README.md`, `.gitignore`): chỉ thêm phần mình, không sửa phần người khác.
* **Không commit**: thư mục build, `results/raw/`, file PDF paper, file dữ liệu lớn.
* Cập nhật Status trong bảng tracking khi bắt đầu/xong task, kèm link PR.
