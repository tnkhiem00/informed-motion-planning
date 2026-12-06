# Informed Motion Planning

Bài tập lớn môn **Giải thuật Nâng cao** — Đề tài 1: *Informed & Batch Sampling-based Planning* (**RRT\***, **Informed RRT\*** và đối chiếu **OMPL RRT-Connect** trên không gian liên tục $\mathbb{R}^2$–$\mathbb{R}^4$).

## Tổng quan

- **Bài toán:** Tìm đường đi ngắn nhất không va chạm từ trạng thái đầu đến đích trong không gian liên tục 2D–4D có vật cản dạng hộp trục song song (AABB).
- **Ý tưởng chính:** **RRT\*** đảm bảo tối ưu tiệm cận nhưng lấy mẫu trên toàn không gian nên hội tụ chậm; **Informed RRT\*** thu hẹp việc lấy mẫu trực tiếp vào miền *hyperellipsoid* chứa mọi đường đi có thể tốt hơn nghiệm hiện tại $c_{\text{best}}$, tăng tốc độ hội tụ rõ rệt, đặc biệt khi số chiều tăng.
- **Kiến trúc 2 tầng:**
  ```text
  scene + cấu hình + seed ──▶ Core C++17 (imp_bench / imp_optimal) ──▶ CSV/meta ──▶ Python (thống kê, đồ thị, animation)
  ```

---

## Bắt đầu nhanh (Quick Start)

Yêu cầu trên máy host: **Docker** (macOS Docker Desktop hoặc Linux Docker Engine rootful local), **Bash** và **Python 3.10+**. Xem thêm hướng dẫn chi tiết (kể cả build trực tiếp trên Ubuntu 22.04) tại [docs/setup.md](docs/setup.md).

```bash
# 1. Dựng môi trường Ubuntu 22.04 (GCC, CMake, Eigen3, OMPL 1.5.2, GoogleTest, Python)
docker compose build dev

# 2. Kiểm tra nhanh: build Release, chạy toàn bộ CTest (238 tests) + Python tests + 10 run pilot
bash scripts/reproduce_all.sh --quick

# 3. Tái lập đầy đủ toàn bộ 2.150 run + chi phí tối ưu 2D + bảng & 34 đồ thị PDF (~1h20–1h45)
bash scripts/reproduce_all.sh --full

# 4. Dựng video animation minh họa cây tìm đường & elip informed (C1 & C2)
docker compose run --rm dev bash scripts/make_demo_videos.sh
```

> **Không muốn chờ chạy lại 2.150 run?** Tải bộ dữ liệu thô chính thức từ GitHub Release (mục [Khôi phục bộ dữ liệu chính thức](#khôi-phục-bộ-dữ-liệu-chính-thức)) rồi chạy trực tiếp `python3 analysis/run_analysis.py` trong Docker (~vài chục giây).

---

## Cấu trúc dự án & Phân tách mã nguồn

```text
├── include/imp/          # Thư viện lõi C++17 header-only (templated theo chiều D = 2, 3, 4)
├── src/                  # Entry points (imp_bench, imp_optimal) và adapter OMPL RRT-Connect
├── scenes/               # 12 scene Test + tập Tune cho 3 lớp bài toán C1, C2, C3
├── scripts/              # Tinh chỉnh tham số, chạy batch, tái lập 1 lệnh, profiling & nghiệm thu
├── analysis/             # Pipeline thống kê (Mann–Whitney U), vẽ 34 đồ thị PDF, animation, Planner Arena
├── tests/                # Unit tests C++ (GoogleTest/CTest) và Python (unittest)
├── results/              # Bảng CSV/LaTeX, 34 đồ thị PDF, checksum dataset và dữ liệu CPU profiling
└── docs/                 # SRS, thiết kế kỹ thuật, hướng dẫn cài đặt & biên bản nghiệm thu Phần I
```

### Ranh giới tự cài đặt vs Thư viện sử dụng (SRS §2.2)

| Thành phần | Phạm vi | Vị trí mã nguồn |
| :--- | :--- | :--- |
| **Lõi thuật toán & cấu trúc dữ liệu** | **Nhóm tự cài đặt bằng C++17** (`kd-tree`, `Tree`, `CollisionChecker`, `PathMetrics`, `HyperellipsoidSampler`, `RRT*`, `Informed RRT*`, Visibility Graph + Dijkstra 2D, Benchmark runner & CSV logger) | `include/imp/*.hpp`, `src/bench_main.cpp`, `src/optimal_main.cpp` |
| **Pipeline thực nghiệm, thống kê & trực quan** | **Nhóm tự cài đặt bằng Python/Bash** (sinh scene, tinh chỉnh AS14, chạy batch & tái lập, kiểm định Mann–Whitney U, đồ thị, animation, profiling, verifier §I.9) | `scripts/*`, `analysis/*`, `tests/*.py` |
| **Thuật toán đối chiếu (Baseline)** | **OMPL 1.5.2** — chỉ dùng `ompl::geometric::RRTConnect` qua adapter dùng chung `CollisionChecker` của nhóm | `src/ompl_rrtconnect.cpp`, `src/ompl_adapters.hpp` |
| **Thư viện hạ tầng** | **Eigen3** (vector/ma trận cho hyperellipsoid), **Boost** (phụ thuộc OMPL), **GoogleTest** (unit test C++), `numpy`/`scipy`/`pandas`/`matplotlib` (phân tích Python) | `CMakeLists.txt`, `analysis/requirements.txt` |

---

## Tái lập thực nghiệm & Dữ liệu chính thức

### Ma trận thực nghiệm

Tham số chuẩn được tinh chỉnh trên tập `scenes/tune/` và cố định tại [scripts/as14_selected.py](scripts/as14_selected.py): `eta = 2.0`, `gamma_factor = 1.1`, `goal_bias = 0.2`, `rewire = true`, `clearance_step = 0.2`, `log_interval_ms = 20`; ngân sách thời gian `2.000 ms` (2D) và `5.000 ms` (3D/4D).

| Thí nghiệm | Cấu hình | Số run |
| :--- | :--- | ---: |
| **Main** | `rrt_star`, `informed_rrt_star`, `ompl_rrtconnect` × 12 scene (`scenes/test/`) × seed `0–49` | 1.800 |
| **Ablation (OFAT)** | `informed_rrt_star` trên `c1_b` × 7 biến thể (`reference`, `gamma` 0.5/2/4, `goal_bias` 0/0.05, `no_rewire`) × seed `0–49` | 350 |
| **Tổng cộng** | Chạy tuần tự 1 process/run (tổng ngân sách danh nghĩa `6.100 s`) | **2.150** |

### Chạy tái lập từ đầu

```bash
# Kiểm tra cấu hình lệnh (không chạy benchmark) và môi trường host
python3 -B scripts/run_experiments.py --dry-run --experiment main
python3 -B scripts/run_experiments.py --dry-run --experiment ablation
bash scripts/env_info.sh --host

# Chạy thử nhanh (build + toàn bộ CTest/Python tests + 10 run pilot trên c1_b seed 0)
bash scripts/reproduce_all.sh --quick

# Chạy đầy đủ: build → test → 2.150 run → imp_optimal (2D) → verify manifest → phân tích bảng & đồ thị
bash scripts/reproduce_all.sh --full

# (Tùy chọn) Chỉ sinh và kiểm tra dữ liệu thô, chưa chạy phân tích Python
bash scripts/reproduce_all.sh --full --raw-only
```

Nếu quá trình `--full` bị gián đoạn, chạy lại đúng lệnh đó trên cùng checkout, máy và Docker image để tiếp tục từ `results/raw/as13_manifest.json`.

### Khôi phục bộ dữ liệu chính thức

Bộ dữ liệu thô chính thức cho revision `ff25a8e` (2.150 run, 4.300 file CSV/meta) được phân phối qua GitHub Release thay vì đưa vào Git history:

- **Archive:** [as13-official-data-ff25a8e.tar.gz](https://github.com/tnkhiem00/informed-motion-planning/releases/tag/as13-data-ff25a8e)
- **Checksum SHA-256:** [results/datasets/SHA256SUMS](results/datasets/SHA256SUMS)

```bash
# Kiểm tra toàn vẹn và giải nén tại thư mục gốc repository
sha256sum -c results/datasets/SHA256SUMS   # (khi file .tar.gz ở cùng thư mục kiểm tra)
tar -xzf as13-official-data-ff25a8e.tar.gz
```

Sau khi khôi phục `results/raw/`, `results/env.txt` và `results/optimal.csv`, chạy lại bước phân tích bằng Docker:

```bash
docker compose run --rm dev python3 analysis/run_analysis.py
```

---

## Hướng dẫn sử dụng từng công cụ

### 1. Chạy một lượt benchmark (`imp_bench`) & kiểm thử đơn vị

Trong container Docker (`docker compose run --rm dev bash`, thư mục `/workspace`; nếu build native Ubuntu thì thay `build-docker` bằng `build`):

```bash
cmake -S . -B build-docker -DCMAKE_BUILD_TYPE=Release -DIMP_USE_SYSTEM_GTEST=ON
cmake --build build-docker --parallel

# Chạy toàn bộ 238 unit test C++ (KdTree, Collision, Sampler, Tree, RRTStar, OMPL, CLI...)
ctest --test-dir build-docker --no-tests=error --output-on-failure

# Chạy một lượt Informed RRT* (2D/3D/4D)
./build-docker/imp_bench \
  --planner informed_rrt_star --scene scenes/test/c1_b.scene \
  --seed 0 --run-id 0 --time-ms 2000 --eta 2.0 --gamma-factor 1.1 --goal-bias 0.2 \
  --log-interval-ms 20 --out results/raw/smoke/informed.csv

# Chạy baseline OMPL RRT-Connect
./build-docker/imp_bench \
  --planner ompl_rrtconnect --scene scenes/test/c2_w06.scene \
  --seed 7 --run-id 7 --time-ms 2000 --eta 2.0 --log-interval-ms 20 \
  --out results/raw/smoke/ompl.csv
```

> Chi tiết mã thoát, quy ước dòng replay/hoàn tất của CSV OMPL và định dạng `--dump-tree` xem tại [docs/cli-and-formats.md](docs/cli-and-formats.md).

### 2. Tính chi phí tối ưu tham chiếu 2D (`imp_optimal`)

```bash
./build-docker/imp_optimal --scene scenes/test/c1_b.scene --out build-docker/optimal.csv
ctest --test-dir build-docker -R '^Optimal' --output-on-failure
```

Công cụ chỉ nhận scene **2D**, dựng Visibility Graph (dịch góc vật cản ra ngoài một khoảng dung sai $\varepsilon$) và chạy Dijkstra để sinh bảng `scene_id,c_star` phục vụ tính *optimality gap*. Xem thêm cách lọc scene 2D hàng loạt và giới hạn dung sai $\varepsilon$ tại [docs/cli-and-formats.md](docs/cli-and-formats.md#3-chi-tiết-công-cụ-tính-chi-phí-tham-chiếu-2d-imp_optimal).

### 3. Phân tích thống kê & Dựng video mô phỏng

```bash
# Sinh toàn bộ bảng CSV/LaTeX, 34 đồ thị PDF và planner_arena.db (chi tiết tại analysis/README.md)
docker compose run --rm dev python3 analysis/run_analysis.py

# Dựng video MP4 & ảnh khung cuối cho C1 (c1_a) và C2 (c2_w06) tại results/videos/
docker compose run --rm dev bash scripts/make_demo_videos.sh
```

Xem mô tả chi tiết các bảng và hình tại [analysis/README.md](analysis/README.md).

### 4. Profiling CPU & Kiểm tra nghiệm thu Phần I

**CPU Profiling (`perf`, native Linux/WSL2):** chạy tách biệt với đợt đo benchmark trên máy có `perf` và `kernel.perf_event_paranoid <= 0`. Script tự build bản Release kèm symbol (`-O3 -DNDEBUG -g -fno-omit-frame-pointer`) vào `build-profile/`, tự chọn `perf` & sự kiện phù hợp (`--event auto`, kiểm tra `perf evlist`) và xuất `perf.data`, `perf_report.txt`, `metadata.json`.

```bash
# Profiling một run đơn lẻ
bash scripts/profile.sh --planner informed_rrt_star --scene scenes/test/c1_b.scene \
  --seed 0 --time-ms 10000 --out-dir results/profiling/custom

# Chạy đủ bộ 3 lớp chuẩn C1 (c1_b), C2 (c2_w02), C3 (c3_4d_a)
bash scripts/profile.sh --suite --out-dir results/profiling --seed 0 --time-ms 10000
```

**Kiểm tra tự động 5 tiêu chí nghiệm thu Phần I (§I.9) & Unit test:**

```bash
# Kiểm tra nhanh các đầu ra §I.9 trên workspace hiện tại
python3 -B scripts/verify_phase1.py

# Kiểm tra nghiêm ngặt toàn bộ 5 tiêu chí đối chiếu bản tái lập sạch (gồm CTest & 6 bộ test Python trong Docker)
# (Nếu kiểm tra trên workspace đã build theo docs/setup.md, bỏ --root và dùng mặc định --build-dir build-docker)
python3 -B scripts/verify_phase1.py \
  --root /tmp/imp-as15-repro \
  --run-tests --use-docker-tests --build-dir build-as13-repro \
  --videos-dir /tmp/imp-as15-repro/results/videos \
  --repro-dir /tmp/imp-as15-repro \
  --strict

# Chạy unit test cho profiling và công cụ nghiệm thu
python3 -B tests/test_profile.py -v
python3 -B tests/test_verify_phase1.py -v
```

---

## Kết quả Phần I đã có sẵn trong repository

| Sản phẩm | Đường dẫn | Nội dung chính |
| :--- | :--- | :--- |
| **Bảng thống kê & kiểm định** | `results/tables/` | `as11_summary`, `as11_mann_whitney` (114 cặp $p$-value), `as11_optimality_gap` (`.csv` & `.tex`), `as11_runs.csv` (2.150 run), `as14_*.csv` |
| **Đồ thị thực nghiệm** | `results/figures/` | 34 file PDF: 12 `cost–time`, 12 `success–time`, 8 `optimality gap` (2D), `runtime_loglog.pdf`, `c1_b_ablation.pdf` |
| **Profiling CPU (C1/C2/C3)** | [results/profiling/README.md](results/profiling/README.md) | 3 bộ `perf.data` + `perf_report.txt` + `metadata.json` và phân tích hàm tốn CPU nhất |
| **Biên bản nghiệm thu Phần I** | [docs/acceptance-phase1.md](docs/acceptance-phase1.md) | Nghiệm thu đủ **5/5 tiêu chí §I.9 (`PASS`)**, tái lập sạch từ đầu thành công |

---

## Tài liệu tham khảo

- [Đặc tả yêu cầu kỹ thuật (SRS)](docs/requirements/SRS.md)
- [Hướng dẫn cài đặt môi trường & build](docs/setup.md)
- [Tham chiếu CLI, định dạng CSV/tree-dump & xác minh raw](docs/cli-and-formats.md)
- [Hướng dẫn phân tích thống kê & đồ thị](analysis/README.md)
- [Thiết kế Phần I — lõi bắt buộc](docs/specifications/design/2026-11-17-part1-core-design.md)
- [Thiết kế Phần II — mở rộng FCIT\*/Panda/VAMP](docs/specifications/design/2026-11-17-part2-bonus-design.md)
- [Kế hoạch tổng thể](docs/specifications/plans/2026-11-18-master-plan.md) · [Quy ước đóng góp](CONTRIBUTING.md)
- [Bài báo tham khảo](docs/papers_md/)

## Thành viên

| Thành viên | Phụ trách chính | Kế hoạch |
| :--- | :--- | :--- |
| **Khiêm** *(nhóm trưởng)* | `kd-tree`, `Tree`, CPU profiling, kiểm tra tái lập & nghiệm thu Phần I | [plan-khiem](docs/specifications/plans/2026-11-18-plan-khiem.md) |
| **Vương** | Khung CMake/scene, `HyperellipsoidSampler`, animation cây & elip | [plan-vuong](docs/specifications/plans/2026-11-18-plan-vuong.md) |
| **Long** | `RRT*`, `Informed RRT*`, tinh chỉnh tham số | [plan-long](docs/specifications/plans/2026-11-18-plan-long.md) |
| **Bảo** | `CollisionChecker`, `imp_bench`, baseline OMPL, pipeline chạy batch & tái lập | [plan-bao](docs/specifications/plans/2026-11-18-plan-bao.md) |
| **Hoàng** | Bộ bài toán 3 lớp, `imp_optimal` (2D $c^*$), thống kê & đồ thị | [plan-hoang](docs/specifications/plans/2026-11-18-plan-hoang.md) |

## Nhánh chính

- `main`: phiên bản đã nghiệm thu và sẵn sàng nộp.
- `phase1-core`: nhánh tích hợp Phần I (lõi C++17, thực nghiệm, phân tích và nghiệm thu).
