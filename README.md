# Informed Motion Planning

Bài tập lớn môn **Giải thuật Nâng cao** — Đề tài 1: *Informed & Batch Sampling-based Planning*.

Dự án hướng tới tự cài đặt **RRT\*** và **Informed RRT\*** bằng C++17, so sánh với **RRT-Connect của OMPL** trên các bài toán tìm đường trong không gian liên tục 2–4 chiều. Python được dùng để phân tích thống kê, vẽ đồ thị và tạo video mô phỏng.

> **Trạng thái hiện tại:** phần lõi đang được triển khai theo từng task `ASxx` trên nhánh `phase1-core`. Đã có khung dự án (CMake, GoogleTest, kiểu dữ liệu chung, đọc scene) và môi trường Docker. Các hướng dẫn build/chạy thí nghiệm bên dưới là quy trình dự kiến; mỗi bước chỉ chạy được khi module tương ứng đã được bổ sung.

## Bắt đầu

- Cài môi trường, build và chạy test: [docs/setup.md](docs/setup.md)
- File nào ở đâu, ai giữ, cách thêm module/test, quy tắc branch/PR: [CONTRIBUTING.md](CONTRIBUTING.md)

## Mục tiêu và phạm vi

- Tự xây dựng `kd-tree`, cây tìm đường và bộ kiểm tra va chạm cho không gian 2D, 3D, 4D.
- Cài đặt RRT\* với các bước chọn cha và nối lại cây (*rewire*), sau đó tích hợp lấy mẫu informed để tạo Informed RRT\*.
- So sánh ba thuật toán trên cùng bài toán, bộ kiểm tra va chạm và ngân sách thời gian.
- Đánh giá chất lượng đường đi, tốc độ hội tụ, tỷ lệ thành công và chi phí tính toán bằng các thí nghiệm có seed cố định.
- Tái tạo bảng số liệu, đồ thị và animation bằng một quy trình tự động.

Thiết kế đã chọn **Informed RRT\*** cho phần bắt buộc. Phần mở rộng tùy chọn là tái hiện thực nghiệm **FCIT\*** trên robot **Panda 7-DoF**, sử dụng VAMP và dữ liệu MotionBenchMaker, đồng thời đo tỷ trọng thời gian kiểm tra va chạm. Phần lõi, toàn bộ thực nghiệm, phân tích và profiling được nghiệm thu trong Phase 1, ngày 06/12. Phần mở rộng chỉ bắt đầu ở Phase 2 sau nghiệm thu này.

## Kiến trúc dự kiến

| Thành phần | Trách nhiệm | Công nghệ |
| :--- | :--- | :--- |
| Lõi lập kế hoạch | Cấu trúc dữ liệu, lấy mẫu, kiểm tra va chạm, RRT\*, Informed RRT\* | C++17, Eigen3 |
| Baseline | Chạy RRT-Connect trên cùng định nghĩa bài toán | OMPL |
| Bộ chạy thực nghiệm | Quản lý seed, ngân sách chạy, ghi CSV và thông tin môi trường | C++, Python, Bash |
| Phân tích | Thống kê, kiểm định, đồ thị, animation | NumPy, pandas, SciPy, Matplotlib, FFmpeg |
| Kiểm thử | Kiểm tra độc lập các module lõi | GoogleTest, CTest |

Luồng dữ liệu: **scene + cấu hình + seed → planner C++ → CSV → phân tích Python → bảng, đồ thị, video**.

Mỗi scene mô tả miền giới hạn, điểm đầu, điểm đích và các vật cản hình hộp song song trục (*AABB*). Hàm mục tiêu là tổng độ dài Euclid của đường đi.

## Cấu trúc repository

Các tệp và thư mục **hiện có**:

```text
.
├── README.md
└── docs/
    ├── requirements/
    │   └── SRS.md                 # Đặc tả yêu cầu và tiêu chí nghiệm thu
    ├── specifications/
    │   ├── design/                # Thiết kế phần lõi và phần mở rộng
    │   └── plans/                 # Kế hoạch chung và việc của từng thành viên
    ├── papers_md/                 # Bản Markdown các bài báo tham khảo
    └── Tracking_task.xlsm         # Theo dõi công việc theo mã ASxx
```

Các thành phần **sẽ được triển khai** theo thiết kế:

| Đường dẫn dự kiến | Nội dung |
| :--- | :--- |
| `CMakeLists.txt` | Cấu hình build C++ và kiểm thử |
| `include/imp/` | Các module `Scene`, `CollisionChecker`, `KdTree`, `Tree`, sampler và planner |
| `src/` | Chương trình `imp_bench`, baseline OMPL và công cụ `imp_optimal` cho scene 2D |
| `tests/` | Unit test các module |
| `scenes/tune/`, `scenes/test/` | Tập tinh chỉnh tham số và tập đánh giá |
| `scripts/` | Sinh scene, chạy hàng loạt, ghi môi trường và tái lập thực nghiệm |
| `analysis/` | Đọc CSV, thống kê, đồ thị và animation |
| `results/` | Dữ liệu thô, bảng và hình kết quả |
| `bonus/` | Phần mở rộng FCIT\*/VAMP, tách khỏi phần lõi |
| `report/` | Báo cáo kỹ thuật |

## Môi trường phát triển dự kiến

| Hạng mục | Yêu cầu theo thiết kế |
| :--- | :--- |
| Hệ điều hành tham chiếu | Ubuntu 22.04, chạy trực tiếp hoặc qua WSL2 |
| Trình biên dịch | GCC 11 trở lên, hỗ trợ C++17 |
| Build | CMake 3.16 trở lên; dùng cấu hình `Release` khi đo hiệu năng |
| Thư viện C++ | Eigen3, OMPL; GoogleTest tải bằng CMake `FetchContent` |
| Python | Python 3.10 trở lên; NumPy, pandas, SciPy, Matplotlib |
| Video | FFmpeg |
| Phần mở rộng | VAMP; CPU x86 cần hỗ trợ AVX2 và BMI2 theo thiết kế phần II |

Danh sách phụ thuộc Python sẽ được quản lý trong `analysis/requirements.txt`. Phiên bản thư viện và thông tin CPU, RAM, hệ điều hành, trình biên dịch cần được ghi lại khi thực nghiệm.

## Build và chạy — quy trình dự kiến

**Các lệnh trong mục này chỉ áp dụng sau khi mã nguồn, scene và script tương ứng được bổ sung.**

### 1. Lấy mã nguồn và chuẩn bị Python

```bash
git clone https://github.com/tnkhiem00/informed-motion-planning.git
cd informed-motion-planning

python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r analysis/requirements.txt
```

Cần cài các phụ thuộc C++ và FFmpeg trong bảng môi trường trước khi build.

### 2. Build và kiểm thử phần lõi

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DBUILD_BONUS=OFF
cmake --build build --parallel
ctest --test-dir build --output-on-failure
```

### 3. Chạy một thí nghiệm

Ví dụ giao diện dòng lệnh theo thiết kế, giả định executable được tạo tại `build/imp_bench`:

```bash
mkdir -p results/raw/demo
./build/imp_bench \
  --planner informed_rrt_star \
  --scene scenes/test/c1_a.scene \
  --seed 7 \
  --run-id 7 \
  --time-ms 2000 \
  --log-interval-ms 20 \
  --out results/raw/demo/informed_rrt_star_c1_a_7.csv
```

Ba giá trị planner dự kiến: `rrt_star`, `informed_rrt_star`, `ompl_rrtconnect`. Mỗi process chạy một tổ hợp planner–scene–seed và xuất CSV cùng tệp `.meta` ghi tham số.

### 4. Tái lập toàn bộ thực nghiệm

```bash
bash scripts/reproduce_all.sh
```

Script dự kiến thực hiện **build → kiểm thử → chạy thực nghiệm → phân tích → xuất bảng và hình**. Các lần chạy benchmark được thực hiện tuần tự để hạn chế nhiễu khi đo thời gian; bộ chạy hàng loạt hỗ trợ tiếp tục bằng cách bỏ qua tệp kết quả đã tồn tại.

## Thiết kế thực nghiệm

| Lớp bài toán | Không gian | Trọng tâm đánh giá |
| :--- | :--- | :--- |
| C1 — Cluttered | 2D, nhiều vật cản | Chất lượng đường đi và hội tụ chi phí |
| C2 — Narrow passage | 2D, hành lang hẹp | Tỷ lệ thành công và thời gian có lời giải đầu tiên |
| C3 — High-dimensional | 2D, 3D, 4D | Ảnh hưởng của số chiều và hiệu quả lấy mẫu informed |

Quy ước thực nghiệm theo thiết kế:

- Tách tập tinh chỉnh và tập đánh giá; chốt tham số trên tập tinh chỉnh.
- Chạy **50 lần/thuật toán/instance**, sử dụng seed `0–49` trên tập đánh giá.
- Dùng cùng ngân sách thời gian và cùng bộ kiểm tra va chạm cho ba planner.
- Không bật đơn giản hóa đường đi cho baseline OMPL.
- Báo cáo `median + IQR`, hoặc `mean ± CI 95%` trên các lần chạy thành công kèm tỷ lệ thành công; dùng kiểm định **Mann–Whitney U** cho các cặp planner.
- Phân tích độ nhạy của `gamma_factor`, `goal_bias` và việc bật/tắt `rewire`.

Các chỉ số gồm: tỷ lệ thành công, thời gian tới lời giải đầu, độ dài đường đi, khoảng cách an toàn (*clearance*), độ trơn (*smoothness*), số lần kiểm tra va chạm, số nút mở rộng và bộ nhớ đỉnh. Với scene 2D, dự kiến tính thêm *optimality gap* so với chi phí tham chiếu từ visibility graph và Dijkstra.

Header CSV thống nhất theo SRS:

```text
planner,scene_id,dim,seed,run_id,iter,elapsed_ms,best_cost,clearance,smoothness,collision_checks,nodes_expanded,peak_memory_kb
```

`best_cost = inf` khi chưa tìm được lời giải. Kết quả dự kiến gồm đồ thị cost–time, success–time, log–log, ablation, optimality gap, bảng p-value và video cây tìm kiếm.

## Thành viên và phân công

| Thành viên | Phụ trách chính | Kế hoạch chi tiết |
| :--- | :--- | :--- |
| **Khiêm** — trưởng nhóm | `kd-tree`, cây tìm đường, profiling và kiểm tra tái lập; độ phức tạp thuật toán | [Kế hoạch Khiêm](docs/specifications/plans/2026-11-18-plan-khiem.md) |
| **Vương** | Kiểm tra va chạm, informed sampling, animation | [Kế hoạch Vương](docs/specifications/plans/2026-11-18-plan-vuong.md) |
| **Long** | RRT\*, Informed RRT\*, tinh chỉnh tham số; tích hợp VAMP và bộ đo va chạm | [Kế hoạch Long](docs/specifications/plans/2026-11-18-plan-long.md) |
| **Bảo** | Khung dự án, benchmark, baseline OMPL, pipeline tái lập; thực nghiệm Panda | [Kế hoạch Bảo](docs/specifications/plans/2026-11-18-plan-bao.md) |
| **Hoàng** | Bộ scene, công cụ tính chi phí tham chiếu, thống kê và đồ thị | [Kế hoạch Hoàng](docs/specifications/plans/2026-11-18-plan-hoang.md) |

Lộ trình trong [kế hoạch tổng thể](docs/specifications/plans/2026-11-18-master-plan.md):

| Giai đoạn | Thời gian năm 2026 | Kết quả mục tiêu |
| :--- | :--- | :--- |
| Phase 1 | 18/11–06/12 | Hoàn tất và nghiệm thu core, thí nghiệm đầy đủ, bảng/hình, animation, profiling và tái lập |
| Phase 2 | 07/12–13/12 | Phần mở rộng nếu khả thi; dàn ý + khung báo cáo, template slide và kịch bản video |
| Phase 3 | 14/12–22/12 | Bản nháp 18/12, quay 19/12, hoàn tất báo cáo/slide/video 22/12 |
| Dự phòng | 23/12–25/12 | 3 ngày xử lý lỗi/việc trễ và nộp bài |
| Nộp bài | Chậm nhất 25/12 | Nộp LMS theo kế hoạch nhóm |

Tiến độ từng task được theo dõi trong [Tracking_task.xlsm](docs/Tracking_task.xlsm).

## Quy trình đóng góp

- Mỗi thành viên commit bằng tài khoản Git cá nhân.
- Phase 1: tạo nhánh `p1/<thanh-vien>/<ASxx>-<ten-ngan>` từ `phase1-core`, sau đó mở PR vào `phase1-core`.
- Phase 2: tạo nhánh `p2/<thanh-vien>/<ASxx>-<ten-ngan>` từ `phase2-extension`, sau đó mở PR vào `phase2-extension`.
- PR cần kiểm thử đạt và ít nhất một thành viên khác review. Chỉ nhóm trưởng merge nhánh phase vào `main`; không push trực tiếp vào nhánh phase hoặc `main`.
- Tuân thủ interface, định dạng scene và CSV trong thiết kế; trao đổi với người liên quan trước khi thay đổi.
- Ghi rõ nguồn của mã hạ tầng tham khảo. Phần `kd-tree`, RRT\* và Informed RRT\* phải do nhóm tự viết; OMPL cung cấp baseline RRT-Connect và hạ tầng được phép dùng.

## Tài liệu dự án và tham khảo

- [Đặc tả yêu cầu — SRS](docs/requirements/SRS.md).
- [Thiết kế phần I — lõi bắt buộc](docs/specifications/design/2026-11-17-part1-core-design.md).
- [Thiết kế phần II — FCIT\*/Panda/VAMP](docs/specifications/design/2026-11-17-part2-bonus-design.md).
- [Kế hoạch tổng thể và quy trình Git](docs/specifications/plans/2026-11-18-master-plan.md).
- [Karaman & Frazzoli — Sampling-based Algorithms for Optimal Motion Planning](docs/papers_md/1105.1186v1.md): nền tảng RRT\* và tính tối ưu tiệm cận.
- [Gammell et al. — Informed RRT\*](docs/papers_md/1404.2334v3.md): lấy mẫu trực tiếp trong miền hyperellipsoid.
- [Wilson et al. — FCIT\*](docs/papers_md/2411.17902v2.md): tài liệu cho phần mở rộng.
- [VAMP](docs/papers_md/2309.14545v2.md): kiểm tra va chạm và hạ tầng thực nghiệm robot.
