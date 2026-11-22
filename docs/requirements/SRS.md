# Đặc Tả Yêu Cầu Kỹ Thuật (SRS) — Đề Tài 1: Informed & Batch Sampling-based Planning

* **Mã đề tài**: Nhóm I — Chủ đề 1 (Mức độ: Khá)
* **Quy mô & Thời hạn**: Nhóm 4–5 học viên; thời gian thực hiện 6–8 tuần.
* **Hạn nộp bắt buộc**: Chậm nhất 2 ngày trước ngày thi cuối kỳ qua LMS (nộp trễ trừ 10% điểm báo cáo/ngày, tối đa 3 ngày).
* **Ngôn ngữ & Nền tảng**: Lõi thuật toán bằng **C++17** (`CMake` $\ge$ 3.16); phân tích thống kê và trực quan hóa bằng **Python 3.10+**.

---

## 1. Giới Thiệu & Phạm Vi Dự Án (Introduction & Scope)

### 1.1. Mục đích tài liệu
Tài liệu này đặc tả toàn bộ yêu cầu chức năng (FR), yêu cầu phi chức năng (NFR), quy chuẩn thực nghiệm, yêu cầu phân tích lý thuyết (TR) và tiêu chí nghiệm thu (Acceptance Criteria) cho bài tập lớn môn *Giải thuật Nâng cao (Advanced Algorithms)*. Đây là tài liệu chuẩn để phân công công việc, lập trình, kiểm thử và đối chiếu trước khi nộp bài.

### 1.2. Phạm vi sản phẩm
* **Phần lõi bắt buộc (Core Scope — 100% khung điểm chuẩn)**:
  * Tự cài đặt cấu trúc dữ liệu `kd-tree` và hai thuật toán lập kế hoạch chuyển động tiệm cận tối ưu là **RRT\*** và **Informed RRT\*** (hoặc **BIT\***) hoạt động trên không gian trạng thái liên tục từ $\mathbb{R}^2$ đến $\mathbb{R}^4$.
  * Tích hợp thuật toán đối chiếu (*baseline*) **RRT-Connect** từ thư viện **OMPL**.
  * Thực nghiệm đánh giá thống kê trên $\ge 3$ lớp bài toán, thực hiện đầy đủ 6 phân tích thuật toán chung và 4 chứng minh lý thuyết chuyên sâu của Đề tài 1.
* **Phần mở rộng khuyến khích (Extension Scope — Tối đa +1.0 điểm thưởng)**:
  * Tái hiện thuật toán hiện đại **EIT\*** hoặc **FCIT\*** trên bộ benchmark **MotionBenchMaker** với mô hình cánh tay robot **Panda 7-DoF** (7 bậc tự do) và đo tỷ trọng thời gian *collision checking*.

### 1.3. Tài liệu tham chiếu & Mã nguồn đối chiếu
| Loại tài liệu | Tên công trình / Thư viện | Đường dẫn (URL / Markdown) | Vai trò trong dự án |
| :--- | :--- | :--- | :--- |
| **Paper gốc** | Karaman & Frazzoli (IJRR 2011) — *RRT\*, PRM\** | [arXiv:1105.1186](https://arxiv.org/abs/1105.1186) <br> [Bản Markdown](../papers_md/1105.1186v1.md) | Mã giả RRT\*, công thức bán kính $r_n$, chứng minh tiệm cận tối ưu và độ phức tạp. |
| **Paper gốc** | Gammell et al. (IROS 2014) — *Informed RRT\** | [arXiv:1404.2334](https://arxiv.org/abs/1404.2334) <br> [Bản Markdown](../papers_md/1404.2334v3.md) | Thuật toán lấy mẫu *hyperellipsoid*, chứng minh tập informed và phân tích xác suất theo chiều $d$. |
| **Paper gốc** | Gammell et al. (ICRA 2015) — *BIT\** | [arXiv:1405.5848](https://arxiv.org/abs/1405.5848) <br> [Bản Markdown](../papers_md/1405.5848v7.md) | Tùy chọn thay thế cho Informed RRT\* (lấy mẫu theo batch kết hợp tìm kiếm heuristic). |
| **Paper mở rộng** | Strub & Gammell (IJRR 2022) — *AIT\*/EIT\** | [arXiv:2111.01877](https://arxiv.org/abs/2111.01877) <br> [Bản Markdown](../papers_md/2111.01877v2.md) | Tài liệu gốc để tái hiện **EIT\*** trong phần mở rộng Panda 7-DoF. |
| **Paper mở rộng** | Wilson et al. (ICRA 2025) — *FCIT\** | [arXiv:2411.17902](https://arxiv.org/abs/2411.17902) <br> [Bản Markdown](../papers_md/2411.17902v2.md) | Tùy chọn thay thế cho EIT\* trong phần mở rộng Panda 7-DoF. |
| **Thư viện hạ tầng** | **OMPL** (Open Motion Planning Library) | `https://github.com/ompl/ompl` | Cung cấp baseline `ompl::geometric::RRTConnect`, không gian trạng thái và định dạng **Planner Arena** (`https://plannerarena.org`). |
| **Hạ tầng mở rộng** | **VAMP** & **MotionBenchMaker** | `https://github.com/KavrakiLab/vamp` <br> `https://github.com/KavrakiLab/motion_bench_maker` <br> [Paper VAMP (Markdown)](../papers_md/2309.14545v2.md) | Cung cấp bộ kiểm tra va chạm SIMD tốc độ cao (`arXiv:2309.14545`) và bài toán chuẩn Panda 7-DoF. |

---

## 2. Kiến Trúc Hệ Thống & Ràng Buộc Kỹ Thuật

### 2.1. Kiến trúc 2 tầng (Two-Tier Architecture)
1. **Tầng 1 — Core Planning & Benchmark Engine (C++17)**:
   * Chứa toàn bộ cấu trúc dữ liệu (`kd-tree`, `Tree`), bộ kiểm tra va chạm $\mathbb{R}^2$–$\mathbb{R}^4$, bộ lấy mẫu *hyperellipsoid*, thuật toán `RRT*`, `Informed RRT*` tự cài đặt và wrapper gọi `OMPL RRT-Connect`.
   * Xuất dữ liệu thực nghiệm thô ra định dạng `.csv` chuẩn hóa.
2. **Tầng 2 — Statistical Analysis & Visualization Pipeline (Python 3.10+)**:
   * Đọc file `.csv` từ Tầng 1 để tính toán thống kê (`median`, `IQR`, `mean`, `CI 95%`), chạy kiểm định phi tham số (**Wilcoxon** / **Mann-Whitney**), vẽ đồ thị **cost-time**, đồ thị **log-log runtime**, và dựng video animation đường đi.

### 2.2. Ràng buộc phát triển & Liêm chính học thuật
* **Ranh giới tự cài đặt**: Phần lõi thuật toán (`kd-tree`, `RRT*`, `Informed RRT*` / `BIT*`) **bắt buộc phải tự viết bằng C++17**. Mã nguồn có sẵn trong OMPL (`src/ompl/geometric/planners/rrt/` và `informedtrees/`) chỉ dùng để đối chiếu logic, tuyệt đối không gọi trực tiếp để chạy thực nghiệm chính.
* **Thư viện hạ tầng được phép dùng**: `OMPL` (dựng không gian trạng thái, chạy baseline `RRT-Connect`), `Eigen3` (tính ma trận xoay hyperellipsoid), `Boost`, `GoogleTest` hoặc `Catch2` (unit test), và `VAMP` (cho phần mở rộng).
* **Ghi nguồn & Quản lý Git**:
  * Mọi thành viên bắt buộc phải commit mã nguồn lên Git repository chung bằng **tài khoản Git cá nhân** (dùng để đối chiếu bảng % đóng góp).
  * Mọi đoạn mã hạ tầng tham khảo từ repository công khai phải ghi rõ nguồn gốc và tách bạch phần tự viết với phần sửa đổi.

---

## 3. Yêu Cầu Chức Năng (Functional Requirements)

### FR-1: Cấu trúc dữ liệu `kd-tree` và `Tree`
* **FR-1.1**: Tự cài đặt cấu trúc dữ liệu `kd-tree` hỗ trợ không gian $d \in \{2, 3, 4\}$ với hai thao tác cốt lõi:
  * `nearest(q)`: Tìm 1 nút gần trạng thái $q$ nhất theo chuẩn Euclid $L_2$.
  * `near(q, r_n)`: Tìm tất cả các nút nằm trong siêu cầu tâm $q$, bán kính $r_n = \min\left\{\gamma \left(\frac{\log n}{n}\right)^{1/d}, \eta\right\}$.
* **FR-1.2**: Hỗ trợ chèn nút mới động và cơ chế tái cân bằng định kỳ (periodic rebuild) để duy trì độ sâu cây $O(\log n)$.
* **FR-1.3**: Cấu trúc cây `Tree` lưu trữ quan hệ cha–con, chi phí tích lũy từ gốc $g(v)$, và hỗ trợ cập nhật lan truyền chi phí xuống các nút con (*cost-to-come propagation*) khi thực hiện thao tác `Rewire`.

### FR-2: Bộ kiểm tra va chạm & Đánh giá chất lượng quỹ đạo (`CollisionChecker`)
* **FR-2.1**: Hỗ trợ kiểm tra tính hợp lệ của trạng thái `isValid(q)` và đoạn thẳng nối hai trạng thái `isMotionValid(q_1, q_2)` trên không gian $\mathbb{R}^2$–$\mathbb{R}^4$.
* **FR-2.2**: Tích hợp bộ đếm nguyên tử (*atomic counters*) ghi nhận chính xác tổng số lần gọi kiểm tra va chạm (`collision_checks`) và tổng số nút được mở rộng (`nodes_expanded`).
* **FR-2.3**: Cung cấp hàm hậu xử lý đo lường đủ 3 tiêu chí chất lượng đường đi bắt buộc:
  1. **Độ dài quỹ đạo (*Path Length*)**: Tổng khoảng cách Euclid $\sum_{i=1}^{m-1} \|q_{i+1} - q_i\|_2$.
  2. **Khoảng cách an toàn (*Clearance*)**: Khoảng cách tối thiểu (hoặc trung bình) từ quỹ đạo tới biên vật cản gần nhất.
  3. **Độ trơn (*Smoothness*)**: Tổng bình phương góc bẻ lái tại các điểm ngoặt trên quỹ đạo.

### FR-3: Bộ lấy mẫu Informed (`HyperellipsoidSampler`)
* **FR-3.1**: Khi chưa tìm thấy lời giải đầu tiên ($c_{\text{best}} = \infty$), lấy mẫu đều trên toàn bộ không gian tự do $X$ (kết hợp tham số *goal bias* có thể cấu hình).
* **FR-3.2**: Ngay khi có lời giải với chi phí $c_{\text{best}} < \infty$, chuyển sang lấy mẫu đều trực tiếp bên trong miền *hyperellipsoid* $d$-chiều xác định bởi hai tiêu điểm $x_{\text{start}}, x_{\text{goal}}$, bán trục lớn $a = c_{\text{best}}/2$ và các bán trục nhỏ $b = \sqrt{c_{\text{best}}^2 - c_{\text{min}}^2}/2$ thông qua phép biến đổi tuyến tính $x_{\text{rand}} = C \cdot L \cdot x_{\text{ball}} + x_{\text{center}}$ (theo Thuật toán 2, `arXiv:1404.2334`).

### FR-4: Thuật toán lập kế hoạch lõi (`RRT*` & `Informed RRT*` / `BIT*`)
* **FR-4.1**: Cài đặt hoàn chỉnh vòng lặp **RRT\*** gồm các bước: `Sample` $\to$ `Nearest` $\to$ `Steer` $\to$ `Near` $\to$ `ChooseParent` $\to$ `InsertNode` $\to$ `Rewire`.
* **FR-4.2**: Cài đặt **Informed RRT\*** (hoặc **BIT\***) kế thừa khung RRT\* và tích hợp `HyperellipsoidSampler` (hoặc hàng đợi ưu tiên theo lô của BIT\*), tự động thu hẹp miền lấy mẫu mỗi khi $c_{\text{best}}$ giảm.
* **FR-4.3**: Hỗ trợ dừng theo ngân sách thời gian (`max_time_ms`) hoặc ngân sách số vòng lặp / số lần kiểm tra va chạm (`max_iterations` / `max_collision_checks`).

### FR-5: Thuật toán đối chiếu (`OMPL RRT-Connect`)
* **FR-5.1**: Tích hợp `ompl::geometric::RRTConnect` chạy trên cùng định nghĩa bài toán (điểm đầu, điểm đích, danh sách vật cản) và cùng ngân sách thời gian để làm mốc so sánh.

### FR-6: Hệ thống Benchmark ($\ge 3$ lớp bài toán)
Hệ thống phải định nghĩa tối thiểu 3 lớp bài toán có hạt giống ngẫu nhiên (*seed*) cố định:
* **Lớp 1 — Môi trường nhiều vật cản ($\mathbb{R}^2$ Cluttered / MovingAI grid)**: Đánh giá khả năng tối ưu độ dài, độ trơn và tốc độ hội tụ chi phí.
* **Lớp 2 — Môi trường hành lang hẹp ($\mathbb{R}^2$ hoặc $\mathbb{R}^3$ Narrow Passage)**: Đánh giá tỷ lệ thành công (*success rate*) và thời gian tìm thấy lời giải đầu tiên.
* **Lớp 3 — Không gian nhiều chiều ($\mathbb{R}^4$ High-Dimensional)**: Đánh giá sự suy giảm hiệu quả của RRT\* thuần túy so với Informed RRT\* khi số chiều $d$ tăng.
* **Tách tập dữ liệu**: Tách bạch rõ ràng **Tập tinh chỉnh tham số (*Tuning Set*)** và **Tập đánh giá báo cáo (*Test Set*)**.

### FR-7: Chuẩn xuất dữ liệu giao tiếp C++ $\to$ Python
Mọi lần chạy thực nghiệm từ C++ phải xuất log ra file `.csv` với cấu trúc cột thống nhất:
```text
planner,scene_id,dim,seed,run_id,iter,elapsed_ms,best_cost,clearance,smoothness,collision_checks,nodes_expanded,peak_memory_kb
```
* Hỗ trợ xuất thêm file dữ liệu định dạng `.db` hoặc `.log` tương thích với công cụ **Planner Arena** của OMPL.

### FR-8: Yêu cầu Mở rộng — Bonus +1.0 điểm (`EIT*` / `FCIT*` trên Panda 7-DoF)
* **FR-8.1**: Tái hiện **EIT\*** (`arXiv:2111.01877`) hoặc **FCIT\*** (`arXiv:2411.17902`) chạy trên mô hình cánh tay robot **Panda 7-DoF** thuộc bộ benchmark **MotionBenchMaker** (tận dụng bộ kiểm tra va chạm từ **VAMP** hoặc **OMPL**).
* **FR-8.2**: Tích hợp bộ đo thời gian chi tiết (*profiler*) để tách bạch và báo cáo tỷ trọng phần trăm thời gian tiêu tốn cho bước *collision checking* trên tổng thời gian lập kế hoạch.

---

## 4. Yêu Cầu Phi Chức Năng & Quy Chuẩn Thực Nghiệm (NFR)

* **NFR-1 (Tính tái lập — Reproducibility)**: Toàn bộ dự án phải biên dịch được qua `CMakeLists.txt` và cung cấp file `README.md` kèm các script tự động sao cho một thành viên khác có thể chạy lại toàn bộ bảng biểu, đồ thị từ đầu trên một máy sạch với bộ seed cố định.
* **NFR-2 (Quy chuẩn thống kê & Công bằng)**:
  * Chạy lặp tối thiểu **50 lần / planner** trên mỗi instance thuộc tập *Test Set*.
  * Các thuật toán so sánh phải sử dụng **cùng ngân sách thời gian** hoặc **cùng số lần đánh giá**; báo cáo phải liệt kê đầy đủ **không gian tham số đã thử nghiệm**.
  * Số liệu tổng hợp phải trình bày bằng `median + IQR` hoặc `mean` $\pm$ `CI 95%`.
  * Mọi kết luận "thuật toán A tốt hơn thuật toán B" bắt buộc phải kèm giá trị $p$-value từ kiểm định phi tham số **Wilcoxon signed-rank** hoặc **Mann-Whitney U**.
  * Ghi rõ cấu hình phần cứng (CPU, RAM), hệ điều hành, phiên bản trình biên dịch/thư viện, thời gian chạy và **bộ nhớ đỉnh (`peak_memory_kb`)**.
* **NFR-3 (Kiểm thử đơn vị — Unit Testing)**: Xây dựng bộ unit test tự động bằng `GoogleTest` hoặc `Catch2` kiểm thử độc lập các module lõi (`kd-tree`, `CollisionChecker`, `HyperellipsoidSampler`) để đảm bảo tính đúng đắn khi ghép code giữa các thành viên.

---

## 5. Yêu Cầu Phân Tích Lý Thuyết (Theoretical Requirements)

Báo cáo kỹ thuật (khuyến khích soạn bằng **LaTeX**) bắt buộc phải trình bày đầy đủ 2 nhóm nội dung lý thuyết sau:

### 5.1. 4 Trọng tâm chuyên môn của Đề tài 1
1. **Chứng minh tính bao phủ của tập Informed** (Nguồn: `arXiv:1404.2334`, Mục III / Theorem 1):
   * Sử dụng bất đẳng thức tam giác Euclid để chứng minh mọi trạng thái $x \in X$ nằm trên quỹ đạo có chi phí $c_{\text{new}} < c_{\text{best}}$ đều thỏa mãn $\|x - x_{\text{start}}\|_2 + \|x_{\text{goal}} - x\|_2 \le c_{\text{new}} < c_{\text{best}}$, tức nằm trọn trong phần trong của *hyperellipsoid* có bán trục lớn $a = c_{\text{best}}/2$ và bán trục nhỏ $b = \sqrt{c_{\text{best}}^2 - c_{\text{min}}^2}/2$.
2. **Phân tích hiệu ứng số chiều $d$** (Nguồn: `arXiv:1404.2334`, Mục III-B):
   * Tính xác suất $P = \lambda(X_{\hat{f}}) / \lambda(X)$ một mẫu ngẫu nhiên đều rơi vào tập informed từ công thức thể tích Lebesgue của hyperellipsoid trong $\mathbb{R}^d$:
     $$\lambda(X_{\hat{f}}) = \frac{\pi^{d/2}}{\Gamma\left(\frac{d}{2} + 1\right)} \cdot \frac{c_{\text{best}} \left(c_{\text{best}}^2 - c_{\text{min}}^2\right)^{(d-1)/2}}{2^d}$$
   * Giải thích sự suy giảm xác suất theo cấp số nhân khi $d$ tăng.
3. **Độ phức tạp mỗi vòng lặp với `kd-tree` và bán kính $r_n$** (Nguồn: `arXiv:1105.1186`, Mục III-D & IV):
   * Chứng minh với bán kính $r_n \propto (\log n / n)^{1/d}$, thể tích quả cầu lân cận $r_n^d \propto \frac{\log n}{n}$ kéo theo số nút kỳ vọng trong vùng truy vấn là $k \approx n \cdot r_n^d = O(\log n)$, giữ chi phí mỗi vòng lặp của `ChooseParent` và `Rewire` ở mức $O(\log n)$.
4. **Phân biệt Probabilistic Completeness và Asymptotic Optimality** (Nguồn: `arXiv:1105.1186`, Mục II & III):
   * Đối chiếu công thức toán học: *Probabilistic completeness* ($\lim_{n \to \infty} P(\text{tìm thấy nghiệm}) = 1$, đạt được ở RRT) so với *Asymptotic optimality* ($P(\lim_{n \to \infty} Y_n^* = c^*) = 1$, đạt được ở RRT\* và Informed RRT\* nhờ cơ chế `Rewire` và tốc độ thu hẹp $r_n$).

### 5.2. 6 Yêu cầu phân tích bắt buộc chung của môn học
1. **Định nghĩa hình thức & Độ khó**: Ký hiệu hóa $X \subseteq \mathbb{R}^d, X_{\text{obs}}, X_{\text{free}}, x_{\text{start}}, X_{\text{goal}}$, hàm mục tiêu $c(\sigma)$ và nêu độ khó tổng quát $\text{PSPACE-hard}$ (kèm trích dẫn Reif 1979 / Hopcroft et al. 1984).
2. **Tính đúng**: Trình bày mã giả RRT\* và Informed RRT\*, bất biến vòng lặp (tính chất cây không chu trình, tính hợp lệ của cạnh trong $X_{\text{free}}$), điều kiện dừng và loại đảm bảo.
3. **Độ phức tạp thời gian và bộ nhớ**: Phân tích worst-case và trung bình mỗi vòng lặp (`Nearest`, `Near`, `ChooseParent`, `Rewire`) cùng bộ nhớ $O(n \cdot d)$ gắn với `kd-tree`.
4. **Kiểm chứng thực nghiệm**: Vẽ đồ thị **log-log** runtime theo số nút $n$ để đối chiếu độ dốc thực tế với lý thuyết $O(\log n)$; thực hiện **profiling** CPU để chỉ ra hàm tốn thời gian nhất.
5. **Thiết kế & Ablation**: Đánh giá độ nhạy tham số hoặc thử nghiệm ablation cho ít nhất 1 lựa chọn thiết kế (ví dụ: hệ số $\gamma$ trong công thức $r_n$, tỷ lệ *goal bias*, hoặc bật/tắt cơ chế `Rewire`).
6. **Optimality gap**: So sánh chi phí lời giải $c_{\text{alg}}$ với lời giải tối ưu $c^*$ (tính bằng **A\*** trên lưới mịn hoặc **Visibility Graph + Dijkstra** trên bản đồ 2D nhỏ) theo công thức $\text{Gap} = (c_{\text{alg}} - c^*) / c^*$.

---

## 6. Tiêu Chí Nghiệm Thu & Sản Phẩm Bàn Giao

### 6.1. Tiêu chí nghiệm thu từng module (Definition of Done)
| Module | Tiêu chí kiểm thử bắt buộc để chốt hoàn thành |
| :--- | :--- |
| **`kd-tree`** | Kết quả truy vấn `nearest` và `near(q, r_n)` khớp 100% với tìm kiếm vét cạn (*brute-force*) trên tập kiểm thử 10.000 điểm ngẫu nhiên từ $\mathbb{R}^2$ đến $\mathbb{R}^4$. |
| **`HyperellipsoidSampler`** | 100% điểm ngẫu nhiên sinh ra thỏa mãn bất đẳng thức $\|x - x_{\text{start}}\|_2 + \|x_{\text{goal}} - x\|_2 \le c_{\text{best}}$ và nằm trong biên không gian $X$. |
| **`CollisionChecker`** | Vượt qua các unit test biên (đoạn thẳng chạm đỉnh vật cản, nằm trọn trong vật cản, đi qua khe hẹp) và đếm chính xác số lần gọi. |
| **Pipeline Tái lập** | Một thành viên không trực tiếp viết code module đó clone repo về máy sạch, làm theo đúng `README.md` và tái tạo thành công toàn bộ bảng số liệu, đồ thị. |

### 6.2. Quy cách 3 sản phẩm nộp qua LMS (Không thuyết trình trực tiếp)
1. **Báo cáo PDF** (khuyến khích soạn bằng LaTeX, không giới hạn số trang):
   * Đủ 9 phần: *Introduction* $\to$ *Problem formulation & complexity* $\to$ *Algorithms* $\to$ *Algorithm analysis* $\to$ *Experiments* $\to$ *Extensions / improvements* $\to$ *Conclusion & limitations* $\to$ *References* $\to$ *Appendix*.
   * **Phụ lục bắt buộc**: Bảng phân công công việc chi tiết (mã nguồn, báo cáo, video), tỷ lệ % đóng góp được tất cả thành viên xác nhận, và **khai báo công cụ AI cùng phạm vi sử dụng**.
2. **Video thuyết trình (20–25 phút)**:
   * Mọi thành viên đều phải trình bày phần mình phụ trách với thời lượng **$\ge 4$ phút / người** và **có hiển thị tên người trình bày trên màn hình**.
   * Bắt buộc có **demo animation** quá trình mở rộng cây / tìm đường đi của robot và kết quả thực nghiệm minh họa.
   * Nộp file trực tiếp hoặc link (YouTube/Google Drive) đặt chế độ **xem công khai không cần đăng nhập**.
3. **Mã nguồn**:
   * Thư mục mã nguồn hoặc link Git repository kèm `README.md`, `CMakeLists.txt`, unit test và các script thống kê.

### 6.3. Rubric chấm điểm (Thang 10)
| Tiêu chí | Trọng số |
| :--- | :---: |
| Thực nghiệm theo metric chuẩn | **25%** |
| Video thuyết trình (20–25 phút) | **25%** |
| Phân tích & thiết kế thuật toán | **20%** |
| Tổng quan & hiểu bài toán | **10%** |
| Phương pháp & cài đặt | **10%** |
| Mã nguồn & tái lập | **10%** |
| Mở rộng / cải tiến (Bonus) | **+1.0 điểm** |

* **Công thức điểm cá nhân**: $\text{Điểm cá nhân} = \text{Điểm nhóm} \times \text{Hệ số cá nhân } (0\text{--}1)$, xác định từ % đóng góp được cả nhóm xác nhận, lịch sử commit trên Git và phần trình bày trong video.
