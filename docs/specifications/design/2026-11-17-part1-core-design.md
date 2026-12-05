# Thiết kế Phần I (Bắt buộc) — Informed Motion Planning (BTL Đề tài 1)

* **Ngày**: 2026-11-17
* **Nguồn yêu cầu**: [`docs/requirements/SRS.md`](../../requirements/SRS.md) (gọi tắt "SRS"). Tài liệu này **không lặp lại** SRS; nó chốt *cách xây* để nhóm chia việc và ghép code không phải hỏi lại nhau.
* **Phạm vi**: Phần I — Bắt buộc (100% khung điểm). Phần mở rộng (+1.0) nằm ở spec riêng [`2026-11-17-part2-bonus-design.md`](2026-11-17-part2-bonus-design.md), chỉ bắt đầu sau nghiệm thu Phần I ngày 06/12 (§I.9); bỏ Phần II giữa chừng không được làm hỏng Phần I.

---

## 0. Mục đích, mục tiêu, phạm vi

**Vì sao làm**: bài tập lớn môn Giải thuật Nâng cao. Điểm nằm chủ yếu ở *thực nghiệm chuẩn metric* (25%) và *video* (25%), sau đó là *phân tích thuật toán* (20%). Thiết kế ưu tiên: **đúng, tái lập được, đo được** — không ưu tiên tốc độ tuyệt đối hay tính tổng quát.

**Mục tiêu**
* Tự viết `kd-tree`, `Tree`, RRT\*, Informed RRT\* bằng C++17, chạy trên ℝ²–ℝ⁴.
* So sánh công bằng với OMPL RRT-Connect trên ≥ 3 lớp bài toán, 50 lần chạy/planner/instance, có p-value.
* Một lệnh tái tạo toàn bộ bảng số liệu + đồ thị từ máy sạch.
* Có dữ liệu cho cả 4 trọng tâm lý thuyết (§SRS 5.1) và 6 phân tích chung (§SRS 5.2).

**Không làm (non-goals)**
* BIT\* (đã chốt Informed RRT\* — xem §Approaches).
* Vật cản hình tuỳ ý (đa giác, mesh) ở Phần I; ràng buộc động học (non-holonomic).
* GUI tương tác. Animation chỉ là video xuất từ Python.
* Chạy song song nhiều run cùng lúc (làm nhiễu số đo thời gian).

**Anti-goals** (dù chạy được vẫn coi là thất bại)
* Gọi planner RRT\*/Informed RRT\* của OMPL trong thực nghiệm chính (vi phạm liêm chính, SRS §2.2).
* So sánh không cùng bộ kiểm tra va chạm hoặc không cùng ngân sách thời gian → kết luận vô giá trị.
* Kết quả không tái lập được bằng seed.

---

## Approaches (đã chốt cùng người dùng)

**Thuật toán lõi Phần I** — đã cân nhắc:
1. **Informed RRT\*** *(chọn)*: là RRT\* + thay bộ lấy mẫu; tái dùng toàn bộ khung RRT\*; cả 4 chứng minh lý thuyết của SRS bám vào paper RRT\*/Informed RRT\*; ablation "bật/tắt informed" gần như miễn phí.
2. **BIT\***: hội tụ nhanh hơn (paper BIT\* §V) nhưng phải thêm 2 hàng đợi ưu tiên, pruning, cập nhật kiểu LPA\* — rủi ro lỗi cao với nhóm chưa có kinh nghiệm, không cộng điểm bonus. Loại.

---

# PHẦN I — BẮT BUỘC

## I.1. Nền tảng & phụ thuộc

| Hạng mục | Lựa chọn |
| :--- | :--- |
| OS tham chiếu | Ubuntu 22.04. Quy trình tái lập AS13 hỗ trợ Docker trên Linux (rootful local) và macOS (Docker Desktop); bộ dữ liệu chính thức đo trong container Ubuntu 22.04 trên cùng một MacBook Apple M4 |
| C++ | C++17, GCC ≥ 11, CMake ≥ 3.16, build `Release` (`-O3 -DNDEBUG`) cho thực nghiệm |
| Thư viện C++ | `Eigen3` (apt), `OMPL` (apt `libompl-dev`), `GoogleTest` (CMake `FetchContent`, không cần cài) |
| Python | 3.10+, `numpy`, `pandas`, `scipy`, `matplotlib` (ghi trong `analysis/requirements.txt`); `ffmpeg` cho video |
| Không dùng | thư viện parse JSON/YAML — định dạng file tự đơn giản (§I.3) để tránh thêm phụ thuộc |

## I.2. Cấu trúc thư mục

```text
CMakeLists.txt              # option BUILD_BONUS=OFF; add_subdirectory(bonus) chỉ khi ON
include/imp/                # header-only phần lớn (template theo D)
  types.hpp                 # State<D>, Box<D>, tiện ích
  scene.hpp                 # Scene<D> + đọc file .scene
  collision_checker.hpp     # CollisionChecker<D> + bộ đếm
  kdtree.hpp                # KdTree<D>
  tree.hpp                  # Tree<D>
  sampler.hpp               # UniformSampler / HyperellipsoidSampler
  rrt_star.hpp              # RRTStar<D> (cả RRT* lẫn Informed RRT*)
  path_metrics.hpp          # length, clearance, smoothness
  csv_logger.hpp
src/
  bench_main.cpp            # exe `imp_bench`: chạy 1 run (planner, scene, seed) → 1 file CSV
  ompl_rrtconnect.cpp       # baseline, dùng chung CollisionChecker
  optimal_main.cpp          # exe `imp_optimal`: c* bằng Visibility Graph + Dijkstra (2D)
tests/                      # GoogleTest, 1 file / module
scenes/{tune,test}/*.scene  # file scene sinh sẵn, commit vào repo
scripts/
  gen_scenes.py             # sinh scene theo seed (chạy 1 lần, kết quả được commit)
  run_experiments.py        # vòng lặp gọi imp_bench; bỏ qua run đã có file (resume)
  experiments.py            # khai báo các thí nghiệm (dict Python)
  env_info.sh               # ghi CPU/RAM/OS/compiler/lib version → results/env.txt
  reproduce_all.sh          # build → test → run → analyze, 1 lệnh
analysis/
  load.py, stats.py, plots.py, animate.py, planner_arena.py
results/                    # gitignore raw/, commit figures/ và tables/ cuối cùng
bonus/                      # PHẦN II, không được include từ Phần I
report/                     # LaTeX
```

## I.3. Mô hình bài toán & định dạng scene

* **Không gian**: `X = [lo, hi]^d`, d ∈ {2, 3, 4}. Chi phí = độ dài Euclid.
* **Vật cản**: hộp chữ nhật song song trục (**AABB**) trong ℝᵈ. Lý do: dùng chung cho mọi d, kiểm tra đoạn thẳng **chính xác** (slab test), khoảng cách điểm–hộp có công thức đóng → clearance chính xác, unit test biên dễ.
* **Đích**: một **trạng thái** `x_goal` (không phải vùng). Lời giải phải nối chính xác tới `x_goal` → `c_best` là chi phí tới đúng tiêu điểm của elip, giữ tính admissible của tập informed.
* **File `.scene`** (text, mỗi dòng 1 lệnh, `#` là comment):

```text
dim 2
bounds 0 0 100 100          # lo... hi...
start 5 5
goal 95 95
box 10 10 20 40             # lo... hi...
box 30 0 35 60
```

`Scene<D>` đọc file; sai `dim` so với template → báo lỗi rõ ràng và thoát.

## I.4. Module C++ và interface

Mọi module là template theo `D` (hằng biên dịch). `imp_bench` đọc `dim` trong file scene rồi dispatch `switch (dim) { case 2: run<2>(…); case 3: …; case 4: … }`. `State<D> = Eigen::Matrix<double, D, 1>`.

### I.4.1. `CollisionChecker<D>` (FR-2)
```cpp
bool isValid(const State& q);                       // trong bounds và không trong box nào
bool isMotionValid(const State& a, const State& b); // slab test đoạn [a,b] với từng box — chính xác, không rời rạc hoá
double clearance(const State& q);                   // min khoảng cách tới box và tới biên X
uint64_t stateChecks, motionChecks;                 // bộ đếm
```
* **Quy ước biên**: chạm biên hộp (đỉnh, cạnh, mặt) = **va chạm** (hộp đóng). Unit test phải phủ: chạm đỉnh, nằm trong hộp, đi qua khe hẹp đúng bằng/lớn hơn khe.
* **`collision_checks`** trong CSV = `stateChecks + motionChecks`.
* **Bộ đếm**: SRS ghi "atomic". Planner chạy đơn luồng nên `std::atomic<uint64_t>` với `memory_order_relaxed` là đủ và rẻ; giữ atomic để thoả SRS.
* Duyệt tuyến tính qua mọi box. `// ponytail: O(#boxes) mỗi check; thêm BVH nếu scene > vài nghìn box`.

### I.4.2. `KdTree<D>` (FR-1.1, FR-1.2)
```cpp
void insert(const State& q, int id);
int  nearest(const State& q) const;                              // id gần nhất (L2)
void near(const State& q, double r, std::vector<int>& out) const; // mọi id có ‖·‖ ≤ r
```
* Cây kd lưu điểm trong nút, chia theo trục `depth % D`. Chèn động không cân bằng.
* **Rebuild định kỳ**: khi số điểm đạt `2 × kích thước lần rebuild trước` → dựng lại cân bằng bằng median (`std::nth_element`). Chi phí trừ dần O(log n)/lần chèn.
* DoD: khớp 100% brute-force trên 10.000 điểm ngẫu nhiên, d = 2, 3, 4 (cả `nearest` lẫn `near`, so sánh *tập* id).

### I.4.3. `Tree<D>` (FR-1.3)
Mảng song song theo id: `state[]`, `parent[]`, `cost[]` (g(v)), `children[]` (vector id). `changeParent(v, newParent, newCost)` cập nhật cha–con và **lan truyền** `Δcost` xuống toàn bộ cây con bằng DFS lặp (không đệ quy). Bất biến kiểm trong test: không chu trình; `cost[v] = cost[parent] + ‖v − parent‖` với mọi v.

### I.4.4. Sampler (FR-3)
* `UniformSampler`: đều trên `X` (không lọc va chạm ở đây — planner tự kiểm). Goal bias `p_goal`: với xác suất `p_goal` trả về `x_goal`.
* `HyperellipsoidSampler`: theo Thuật toán 2 của `arXiv:1404.2334`:
  `x = C · L · x_ball + x_center`, `C` từ SVD (`Eigen::JacobiSVD`) — tính **một lần** vì tiêu điểm cố định; `L = diag(c_best/2, √(c_best² − c_min²)/2, …)` tính lại mỗi khi `c_best` đổi; `x_ball` lấy đều trong hình cầu đơn vị (Gaussian chuẩn hoá × `U^{1/D}`).
* Mẫu rơi ngoài `X` → **lấy lại** (rejection). Lý do: DoD yêu cầu 100% mẫu nằm trong `X`.
* Goal bias giữ **giống hệt** nhau ở RRT\* và Informed RRT\* (kể cả sau khi có lời giải), để hai planner chỉ khác nhau ở bộ lấy mẫu → so sánh và ablation "informed on/off" chỉ thay đổi một yếu tố. *(Quyết định của người viết spec.)*
* RNG: `std::mt19937_64` seed từ `--seed`; mọi ngẫu nhiên của một run đi qua đúng một RNG.

### I.4.5. `RRTStar<D>` — một class cho cả hai planner (FR-4)
```cpp
struct Options {
  bool   informed = false;   // false = RRT*, true = Informed RRT*
  bool   rewire   = true;    // ablation
  double eta;                // bước steer tối đa, cũng là trần của r_n
  double gamma_factor = 1.1; // γ = gamma_factor × γ*  (ablation)
  double goal_bias = 0.05;
  double max_time_ms; long max_iterations; long max_collision_checks; // dừng theo cái nào đến trước
  double log_interval_ms;    // chu kỳ ghi 1 dòng CSV
};
```
* Vòng lặp: `Sample → Nearest → Steer(η) → isMotionValid → Near(r_n) → ChooseParent → Insert → Rewire` (đúng FR-4.1). Không có class con: "kế thừa khung" của FR-4.2 được hiện thực bằng cờ `informed`. Tên planner trong CSV: `rrt_star`, `informed_rrt_star`.
* `r_n = min(γ (log n / n)^{1/d}, η)`, `γ* = (2 (1 + 1/d))^{1/d} (λ(X_free)/ζ_d)^{1/d}` (ngưỡng RRT\*, Theorem 38, `arXiv:1105.1186`; khác ngưỡng PRM\* ở Theorem 34). Thay `λ(X_free)` bằng `λ(X)` — cận trên, nên γ luôn ≥ ngưỡng thật (paper BIT\* §V cũng làm vậy); tránh trường hợp hộp chồng lấn làm thể tích tự do bị tính thiếu hoặc âm.
* **Nối đích**: sau khi chèn `v`, nếu `‖v − x_goal‖ ≤ η` và `isMotionValid(v, x_goal)`, cập nhật ứng viên `c_best = min(c_best, g(v) + ‖v − x_goal‖)`. Sau `Rewire`, `c_best` được tính lại từ tập nút đã nối đích (chi phí các nút có thể giảm). `x_goal` không được chèn vào kd-tree.
* Informed: mỗi khi `c_best` giảm → `sampler.setCost(c_best)`. **Không prune** cây (Informed RRT\* gốc có pruning, nhưng không bắt buộc cho đảm bảo AO; bỏ để giữ thiết kế đơn giản — nếu cần thì là cải tiến thử nghiệm).
* `nodes_expanded` = số nút trong cây.

### I.4.6. Baseline `ompl_rrtconnect.cpp` (FR-5)
* `RealVectorStateSpace(D)` với cùng bounds; `StateValidityChecker` gọi `CollisionChecker::isValid`; **`MotionValidator` tuỳ chỉnh** gọi `isMotionValid` → hai bên dùng **cùng** hàm va chạm và **cùng** bộ đếm.
* `ompl::geometric::RRTConnect`, range = `η` giống planner của nhóm; không bật path simplification.
* RRT-Connect không anytime: gọi `solve(time_ms)` một lần, đo thời điểm tìm thấy lời giải. Sau khi `solve` trả về, **sinh các dòng CSV theo cùng lưới thời gian** (`best_cost = inf` trước thời điểm tìm thấy, hằng số sau đó) để vẽ chung đồ thị cost–time.
* Seed: `ompl::RNG::setSeed(seed)` — chỉ có hiệu lực một lần mỗi process. Đây là một lý do chọn "1 process / run" (§I.5).

### I.4.7. Path metrics (FR-2.3)
Tính trên đường đi tốt nhất tại mỗi lần ghi log (trống nếu chưa có lời giải):
* `best_cost` = độ dài; `inf` nếu chưa có lời giải.
* `clearance` = **min** khoảng cách tới vật cản dọc đường đi, rời rạc hoá mỗi đoạn với bước `clearance_step` (mặc định `η/10`). `// ponytail: lấy mẫu dọc đoạn, xấp xỉ; công thức chính xác đoạn–hộp nếu cần`.
* `smoothness` = Σ θᵢ², θᵢ là góc bẻ lái tại đỉnh trung gian i.
* **Công bằng thời gian**: đồng hồ ngân sách (`elapsed_ms`) **tạm dừng** khi ghi log/tính metric; chỉ thời gian lập kế hoạch được tính vào `max_time_ms`. Lệnh gọi `isValid` trong `clearance` **không** cộng vào `collision_checks`.

### I.4.8. `imp_optimal` — c\* tham chiếu (SRS 5.2.6)
Chỉ cho scene 2D. Visibility graph: đỉnh = start, goal, 4 góc mỗi hộp **nới ra ε** (ε = 1e-6 × kích thước X, để không bị coi là chạm biên); cạnh nếu `isMotionValid`; Dijkstra (`std::priority_queue`). Dùng lại `CollisionChecker` → cùng ngữ nghĩa va chạm. Xuất `results/optimal.csv: scene_id,c_star`.

## I.5. Chạy thực nghiệm

* **1 process = 1 run** `(planner, scene, seed)`:
  `imp_bench --planner informed_rrt_star --scene scenes/test/c1_a.scene --seed 7 --run-id 7 --time-ms 2000 --log-interval-ms 20 [--gamma-factor …] [--goal-bias …] [--no-rewire] --out results/raw/<exp>/<planner>/<scene>_<seed>.csv`
  Lý do: `peak_memory_kb` = `VmHWM` trong `/proc/self/status` cuối run là đúng cho run đó; seed OMPL sạch; một run crash không giết cả thí nghiệm.
* `scripts/run_experiments.py`: đọc `experiments.py`, chạy **tuần tự**, bỏ qua file đã tồn tại (resume được), ghi log tiến độ.
* **Công bằng**: cùng `time_ms` cho mọi planner trong một thí nghiệm; `collision_checks` được ghi để có thể so theo "cùng số lần đánh giá".
* **Định dạng CSV**: đúng header SRS FR-7, mỗi dòng là một mốc thời gian (`iter` = số vòng lặp tới mốc đó) + một dòng cuối khi dừng:
  `planner,scene_id,dim,seed,run_id,iter,elapsed_ms,best_cost,clearance,smoothness,collision_checks,nodes_expanded,peak_memory_kb`
  Tham số planner của run được ghi vào file `.meta` cạnh CSV (`key=value`), để báo cáo liệt kê không gian tham số (NFR-2).
* **Dump cây cho animation**: cờ `--dump-tree file.txt` ghi sự kiện `add id parent x…`, `rewire id newparent`, `best cost`, theo `iter`. Chỉ dùng cho run demo, không dùng trong run đo thời gian.

## I.6. Benchmark (FR-6)

Scene sinh bằng `scripts/gen_scenes.py` với seed cố định rồi **commit file** (tái lập không phụ thuộc phiên bản numpy).

| Lớp | Mô tả | d | Tuning | Test |
| :--- | :--- | :---: | :--- | :--- |
| C1 Cluttered | ~40–80 hộp ngẫu nhiên, không che start/goal | 2 | 2 instance | 3 instance |
| C2 Narrow passage | tường chắn giữa, 1 khe độ rộng `w` | 2 | `w` trung bình | 3 mức `w` (rộng → hẹp) |
| C3 High-dim | hộp ngẫu nhiên cùng mật độ thể tích | 2, 3, 4 | 1 instance/d | 2 instance/d |

* Tuning set dùng để chọn `η`, `gamma_factor`, `goal_bias`, `time_ms`; **cấm** chạy tuning trên test set. `experiments.py` import tham số đã chốt từ `scripts/as14_selected.py`.
* Test set: 50 run/planner/instance, seed 0–49. Ba planner: `rrt_star`, `informed_rrt_star`, `ompl_rrtconnect`.
* C3 với d = 2, 3, 4 cùng generator cho phép đối chiếu thực nghiệm với phân tích P = λ(X_f̂)/λ(X) (SRS 5.1.2).
* Ablation (SRS 5.2.5) dùng OFAT với `informed_rrt_star` trên `c1_b`. Reference dùng gamma 1.1, goal bias 0.2 và bật rewire. Sáu biến thể lần lượt đổi gamma thành 0.5, 2 hoặc 4, goal bias thành 0 hoặc 0.05, hoặc tắt rewire. Chạy riêng từng cấu hình, kể cả reference, với seed 0–49 và 2 s/run.
* Ngân sách đã chốt là 2 s cho d = 2 và 5 s cho d = 3–4. Mỗi run dùng eta/range 2.0, clearance step 0.2 và log interval 20 ms.

## I.7. Phân tích Python (Tầng 2)

* `load.py`: đọc cặp CSV/meta trong `results/raw/as13_manifest.json`, giữ khóa experiment, planner, scene và seed, rồi join `results/optimal.csv` theo `scene_id`.
* `stats.py` cho mỗi `(scene, planner)`:
  * success rate theo thời gian (+ Clopper–Pearson 95%);
  * thời gian tới lời giải đầu;
  * `best_cost` cuối: `median + IQR` trên **mọi** run (run thất bại = `inf`; nếu success < 50% thì median là `inf` và ghi như vậy), và `mean ± CI95` **chỉ trên run thành công**, luôn kèm success rate bên cạnh;
  * **Mann–Whitney U** cho mọi cặp planner trên cost cuối và thời gian tới lời giải đầu (run giữa các planner độc lập, không ghép cặp theo seed). Run không có lời giải: cost = `inf` (test theo hạng xử lý được). Xuất bảng `results/tables/*.csv` + `.tex`.
  * Optimality gap `(c_alg − c*)/c*` cho scene 2D.
* `plots.py`: cost–time (median + IQR band), success–time, log–log thời gian/vòng lặp theo n kèm đường tham chiếu `log n`, ablation, gap theo thời gian.
* `animate.py`: đọc dump cây → mp4 (matplotlib `FuncAnimation` + ffmpeg), vẽ elip informed khi `c_best` đổi.
* `planner_arena.py`: CSV → SQLite `.db` theo schema của `ompl_benchmark_statistics.py` (FR-7 "hỗ trợ xuất thêm"). Ưu tiên thấp nhất trong Phần I.
* **Profiling** (SRS 5.2.4, Khiêm, AS15, 02/12–04/12): triển khai `scripts/profile.sh` nhận planner, scene/problem, seed, thời lượng run và thư mục đầu ra; chạy `perf record` một run dài cho mỗi lớp C1/C2/C3 sau khi core chạy đầu–cuối và chốt tham số ngày 30/11; đo trên máy riêng hoặc khác thời điểm benchmark. Lưu `perf.data`, metadata (lệnh đầy đủ, planner, scene/problem, seed, cấu hình build, thời lượng) và báo cáo `perf report --stdio` nêu các hàm tốn CPU nhất từng lớp dưới `results/profiling/`. Dùng cùng cấu hình Release và seed cố định để chạy lại.

## I.8. Kiểm thử (NFR-3)

GoogleTest, `ctest` chạy trong `reproduce_all.sh` trước khi chạy thực nghiệm:
* `test_kdtree`: brute-force 10.000 điểm × d = 2, 3, 4; cả trước và sau rebuild.
* `test_collision`: các ca biên ở §I.4.1; bộ đếm tăng đúng 1 mỗi lần gọi.
* `test_sampler`: 100.000 mẫu, 100% thoả `‖x − x_s‖ + ‖x_g − x‖ ≤ c_best` và nằm trong `X`; kiểm thử thô tính đều (tỉ lệ mẫu rơi vào nửa elip ≈ 0.5).
* `test_tree`: bất biến cost/không chu trình sau một chuỗi `changeParent` ngẫu nhiên.
* `test_rrt_star`: scene không vật cản → cost hội tụ trong 5% đường thẳng; scene C2 → tìm được lời giải hợp lệ (mọi cạnh `isMotionValid`).

## I.9. Nghiệm thu Phần I — 06/12

Phase 1 (18/11–06/12) hoàn tất toàn bộ core và thực nghiệm. Điều kiện nghiệm thu:

1. Mọi test trong §I.8 đạt; tham số đã chốt trên tuning set ngày 30/11.
2. Thí nghiệm chính và ablation đủ 50 run/planner/instance hoàn tất ngày 04/12; CSV, metadata và thông tin môi trường đầy đủ.
3. Có đủ bảng/hình cost–time, success–time, log–log, ablation, gap và p-value theo thiết kế; chốt ngày 05/12.
4. Có animation cho C1 và C2; có ba profile C1/C2/C3, metadata và nhận xét hàm tốn CPU nhất (AS15, Khiêm, 02–04/12).
5. Ngày 05–06/12, thành viên không viết pipeline clone sạch, làm theo README và tái lập đầy đủ bảng/hình bằng `reproduce_all.sh`.

Chạy thử pipeline ngày 01/12 là mốc nội bộ. Core chỉ được merge vào `main` sau nghiệm thu; nhánh mở rộng được tạo từ bản core đã nghiệm thu. Có thể chuẩn bị script, dàn ý và nội dung báo cáo sớm; trong Phase 2 (07–13/12), các task mở rộng bắt đầu theo lịch trong [master plan](../plans/2026-11-18-master-plan.md), có thể chuẩn bị trước kết luận GO ngày 08/12. Ai còn task core trễ thì ưu tiên core và ghi kế hoạch khắc phục; không chủ động xếp thí nghiệm core sang Phase 2. Báo cáo bàn giao trong Phase 3 (14–22/12): bản nháp đủ 9 phần ngày 18/12, bản final ngày 22/12. Dự phòng 23–25/12.

## I.10. Phân công và lộ trình

Theo [master plan](../plans/2026-11-18-master-plan.md) và các kế hoạch cá nhân trong cùng thư mục; đây là lịch áp dụng thay cho lộ trình 8 tuần trước đây:

| Phase | Thời gian năm 2026 | Đầu ra |
| :--- | :--- | :--- |
| 1 | 18/11–06/12 | Core, kiểm thử, thí nghiệm đầy đủ, phân tích, animation, profiling và tái lập đã nghiệm thu |
| 2 | 07/12–13/12 | Kết quả mở rộng nếu GO; dàn ý + khung báo cáo, template slide và kịch bản video |
| 3 | 14/12–22/12 | Báo cáo, slide, video hoàn chỉnh |
| Dự phòng | 23/12–25/12 | Xử lý lỗi/việc trễ và nộp LMS chậm nhất 25/12 |

Mỗi người tự trình bày phần mình phụ trách trong video (≥ 4 phút, hiển thị tên). Commit bằng tài khoản Git cá nhân, tuân thủ quy trình review/merge trong master plan.

---

## Để lại cho người xây dựng
* Cấu trúc nội bộ của kd-tree (nút con dạng chỉ số hay con trỏ), cách sinh hộp ngẫu nhiên cụ thể trong `gen_scenes.py`.
* Giá trị cuối của `η`, `time_ms`, `log_interval_ms` — chốt trên tuning set.
* Bố cục hình và mẫu LaTeX của báo cáo.
