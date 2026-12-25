# Dàn ý Báo cáo Kỹ thuật & Bảng Ký hiệu Chung — AS17

* **Đề tài**: Nhóm I — Chủ đề 1: *Informed & Batch Sampling-based Planning* (RRT\*, Informed RRT\*, đối chiếu OMPL RRT-Connect và mở rộng FCIT\* trên Panda 7-DoF qua VAMP)
* **Nhánh thực hiện**: `p2/khiem/AS17-report-outline` (tạo từ `phase2-extension`)
* **Phụ trách khung & dàn ý**: Khiêm (AS17) · **Cả nhóm đóng góp nội dung**: Khiêm (AS21), Vương (AS22), Long (AS23), Bảo (AS24), Hoàng (AS25)
* **Tham chiếu chuẩn**: [SRS](../docs/requirements/SRS.md) (§5.1, §5.2, §6.2, §6.3) · [Kế hoạch tổng thể](../docs/specifications/plans/2026-11-18-master-plan.md) · [Thiết kế Phần I](../docs/specifications/design/2026-11-17-part1-core-design.md) · [Thiết kế Phần II](../docs/specifications/design/2026-11-17-part2-bonus-design.md) · [Biên bản nghiệm thu Phần I](../docs/acceptance-phase1.md)

> **Trạng thái tài liệu**: Đã chốt ngày 09/12/2026 — khung LaTeX `report/` được dựng đồng bộ theo các quyết định ở Mục 0.

---

## 0. Quyết định thiết kế đã chốt

1. **Ngôn ngữ báo cáo & trình biên dịch LaTeX**:
   - Viết bằng **Tiếng Việt** (giữ nguyên thuật ngữ chuyên môn tiếng Anh khi cần, ví dụ *hyperellipsoid*, *rewire*, *asymptotic optimality*, *optimality gap*), tiêu đề 9 chương song ngữ bám chuẩn SRS §6.2.
   - Sử dụng **`pdflatex` + `utf8` + `T5` (`babel[vietnamese]`)** — tương thích mặc định trên Overleaf lẫn TeX Live chuẩn, đồng thời hỗ trợ build qua Docker (`make pdf-docker`) cho máy chưa cài TeX Live.
2. **Cách ghép 5 file `report/sections/<tên>.tex` vào đúng 9 phần SRS**:
   - Giữ đúng 5 file theo quy ước kế hoạch (`khiem.tex`, `vuong.tex`, `long.tex`, `bao.tex`, `hoang.tex`) để mỗi thành viên chỉ sửa file của mình.
   - `main.tex` nạp từng phần nội dung bằng macro thuần TeX `\inputpart{sections/<tên>}{<part_id>}` kết hợp khối `\ifpart{<part_id>} ... \fi` trong từng file thành viên (không cần package ngoài, không xung đột Git).
3. **Cách đưa bảng số liệu AS11 vào báo cáo**:
   - **Không nhúng các bảng raw quá rộng/dài** (`as11_summary.tex` 34 cột, `as11_mann_whitney.tex` 114 dòng) vào báo cáo PDF để tránh làm báo cáo dài và khó đọc.
   - Trong thân bài §5 chỉ trình bày các **bảng tóm tắt chọn lọc** (chuẩn `booktabs`); ở **Phụ lục C** đặt danh sách đường dẫn/link trực tiếp tới các file CSV/TeX đầy đủ trong GitHub repository để giảng viên/người đọc tự tra cứu khi cần.
4. **Phân công mục nhỏ & Kịch bản Phần 6 (*Extensions / Improvements*)**:
   - Đồng bộ ranh giới 5 thành viên theo đúng phần việc đã làm ở Phase 1–2 và chủ đề trình bày ≥ 4 phút ở Phase 3.
   - Phần 6 dự phòng sẵn cấu trúc cho cả 2 nhánh **GO** (FCIT\*/AORRTC/RRTC trên Panda 7-DoF qua VAMP + `cc_fraction` + overhead) và **NO-GO** (trình bày lý do dừng & bằng chứng kỹ thuật từ `bonus/SPIKE.md`), đi kèm mục **6.3 Đề xuất cải tiến kỹ thuật cho hệ thống lõi** từ bằng chứng profiling AS15.

---

## 1. Ma trận phủ yêu cầu SRS & Rubric

| Yêu cầu SRS / Rubric | Nội dung bắt buộc | Mục báo cáo | Người viết |
| :--- | :--- | :--- | :---: |
| **Rubric: Tổng quan (10%)** | Bối cảnh, các hướng tiếp cận, định nghĩa bài toán | §1, §2 | Khiêm |
| **SRS 5.2.1** | Định nghĩa hình thức ($X, X_{\text{obs}}, X_{\text{free}}, c(\sigma)$) & độ khó $\text{PSPACE-hard}$ (Reif 1979; Hopcroft et al. 1984) | §2.1, §2.2 | Khiêm |
| **SRS FR-1** | Cấu trúc `kd-tree` ($d \in \{2,3,4\}$, rebuild định kỳ) & `Tree` (lan truyền chi phí `changeParent`) | §3.1 | Khiêm |
| **SRS FR-2, FR-3** | Kiểm tra va chạm chính xác AABB (slab test) & `HyperellipsoidSampler` (Thuật toán 2, Gammell 2014) | §3.2 | Vương |
| **SRS FR-4 & AS14** | Mã giả RRT\* & Informed RRT\*, lựa chọn thiết kế, bảng không gian tham số tinh chỉnh (`tune/`) | §3.3 | Long |
| **SRS 5.1.3** | Chứng minh $r_n \propto (\log n / n)^{1/d} \implies k = O(\log n)$ láng giềng | §4.1 | Khiêm |
| **SRS 5.2.3** | Độ phức tạp thời gian (worst-case & trung bình) mỗi vòng lặp và bộ nhớ $O(n \cdot d)$ | §4.1 | Khiêm |
| **SRS 5.2.4** | Kiểm chứng thực nghiệm bằng đồ thị log–log (`runtime_loglog.pdf`) & CPU profiling `perf` (C1/C2/C3) | §4.2 | Khiêm |
| **SRS 5.1.1** | Chứng minh tập Informed chứa mọi trạng thái cải thiện lời giải (bất đẳng thức tam giác, Theorem 1) | §4.3 | Vương |
| **SRS 5.1.2** | Công thức thể tích Lebesgue $\lambda(X_{\hat{f}})$ & xác suất $P = \lambda(X_{\hat{f}})/\lambda(X)$ suy giảm theo chiều $d$ | §4.3 | Vương |
| **SRS 5.2.2** | Tính đúng đắn, bất biến vòng lặp (không chu trình, cạnh trong $X_{\text{free}}$, $g(v)$ chuẩn), điều kiện dừng | §4.4 | Long |
| **SRS 5.1.4** | Phân biệt *Probabilistic Completeness* (RRT) vs *Asymptotic Optimality* (RRT\*, Informed RRT\*) | §4.4 | Long |
| **SRS FR-5, FR-6, NFR-1, NFR-2** | Thiết kế 3 lớp bài toán, tách `tune/` vs `test/`, baseline OMPL RRT-Connect công bằng, cấu hình máy & tái lập 1 lệnh | §5.1, §5.2 | Bảo |
| **SRS 5.2.5** | Thiết kế & phân tích thí nghiệm Ablation OFAT trên `c1_b` (7 cấu hình: $\gamma$, goal bias, tắt `Rewire`) | §5.3 | Bảo |
| **SRS NFR-2 & Rubric Thực nghiệm (25%)** | Success rate (Clopper–Pearson 95% CI), thời gian lời giải đầu, cost–time, clearance, smoothness, peak memory, Mann–Whitney U ($p$-value) | §5.4, §5.5 | Hoàng |
| **SRS 5.2.6** | Optimality gap $(c_{\text{alg}} - c^*)/c^*$ trên 8 scene 2D (Visibility Graph + Dijkstra `imp_optimal`) & đối chiếu paper | §5.6 | Hoàng |
| **SRS FR-8 (Bonus +1.0)** | Phần mở rộng FCIT\* trên Panda 7-DoF (VAMP/MotionBenchMaker), đo `cc_fraction` & overhead (hoặc lý do NO-GO) + cải tiến lõi | §6 | Bảo, Hoàng *(+ Khiêm mục cải tiến lõi)* |
| **SRS 6.2** | Kết luận, hạn chế, hướng phát triển; Tài liệu tham khảo; Phụ lục (phân công, % đóng góp xác nhận, khai báo AI) | §7, §8, §9 | Khiêm chủ trì; cả nhóm xác nhận |

---

## 2. Dàn ý chi tiết đủ 9 phần (theo SRS §6.2)

### Phần 1 — Introduction *(Giới thiệu)*
- **Phụ trách**: **Khiêm** (`sections/khiem.tex`, part `intro`)
- **Nội dung chính**:
  - Động lực của bài toán lập kế hoạch chuyển động (*motion planning*) trong không gian cấu hình liên tục nhiều chiều $\mathbb{R}^d$ (robot di động, cánh tay robot nhiều bậc tự do).
  - Tổng quan các hướng tiếp cận chính và ưu/nhược điểm: phương pháp chính xác/hình học (*Visibility Graph*, *Cell Decomposition*), phương pháp rời rạc hoá lưới (*A\**, *Dijkstra* — bùng nổ theo số chiều), và phương pháp lấy mẫu ngẫu nhiên (*Sampling-based Motion Planning*: PRM, RRT, RRT-Connect, RRT\*, Informed RRT\*, BIT\*, AIT\*/EIT\*, FCIT\*).
  - Câu hỏi nghiên cứu cốt lõi của bài tập lớn: (1) Hiệu quả hội tụ của Informed RRT\* so với RRT\* và baseline OMPL RRT-Connect khi mật độ vật cản, độ rộng khe hẹp và số chiều $d$ thay đổi; (2) Mức độ phù hợp giữa lý thuyết độ phức tạp $O(\log n)$ và thực đo CPU (`log-log` & `perf`); (3) Vai trò của *collision checking* và cấu trúc láng giềng gần nhất (*nearest-neighbor*) khi mở rộng lên bài toán cánh tay robot 7-DoF.
  - Tóm tắt phạm vi tự cài đặt (C++17 lõi: `kd-tree`, `Tree`, `CollisionChecker`, `HyperellipsoidSampler`, `RRT*`, `Informed RRT*`, `imp_optimal`) tách bạch với thư viện hạ tầng (`OMPL` cho baseline `RRT-Connect`, `Eigen3`, `VAMP` cho phần mở rộng) và bố cục báo cáo.
- **Hình/Bảng**: *(Tuỳ chọn)* Sơ đồ kiến trúc 2 tầng C++17 $\to$ CSV $\to$ Python (vẽ bằng TikZ trong LaTeX).
- **Trích dẫn**: `lavalle1998rrt`, `kuffner2000rrtconnect`, `karaman2011sampling`, `gammell2014informed`, `gammell2015bitstar`, `wilson2025fcitstar`.

---

### Phần 2 — Problem Formulation & Complexity *(Phát biểu bài toán & Độ phức tạp)*
- **Phụ trách**: **Khiêm** (`sections/khiem.tex`, part `problem`)
- **Nội dung chính**:
  - **2.1. Định nghĩa hình thức bài toán lập kế hoạch chuyển động tối ưu (SRS 5.2.1)**:
    - Không gian trạng thái $X \subseteq \mathbb{R}^d$, tập vật cản $X_{\text{obs}} \subset X$ (hợp các hộp AABB trong $\mathbb{R}^d$), không gian tự do $X_{\text{free}} = \text{cl}(X \setminus X_{\text{obs}})$ hoặc $X \setminus X_{\text{obs}}$, trạng thái đầu $x_{\text{start}} \in X_{\text{free}}$, vùng/trạng thái đích $X_{\text{goal}} \subseteq X_{\text{free}}$ (trong cài đặt là điểm $x_{\text{goal}}$ với ngưỡng nối $\eta$).
    - Định nghĩa quỹ đạo hợp lệ $\sigma: [0, 1] \to X_{\text{free}}$ liên tục, hàm chi phí độ dài Euclid $c(\sigma)$ và bài toán tìm quỹ đạo tối ưu $\sigma^* = \arg\min_{\sigma \in \Sigma_{\text{free}}} c(\sigma)$ với chi phí tối ưu $c^* = c(\sigma^*)$.
    - Các tiêu chí chất lượng bổ sung (FR-2.3): khoảng cách an toàn tối thiểu (*clearance*) và độ trơn (*smoothness* $= \sum \theta_i^2$).
  - **2.2. Độ khó tính toán $\text{PSPACE-hard}$ (SRS 5.2.1)**:
    - Trình bày kết quả độ khó tổng quát của bài toán *Generalized Mover's Problem* là $\text{PSPACE-hard}$ (Reif, 1979) và *Warehouseman's Problem* (Hopcroft, Schwartz & Sharir, 1984); giải thích vì sao phương pháp chính xác có độ phức tạp hàm mũ theo $d$ (thuật toán Canny $O(n^d)$), dẫn tới nhu cầu chuyển sang các đảm bảo xác suất (*probabilistic completeness*, *asymptotic optimality*).
  - **2.3. Bảng ký hiệu chung**:
    - Bảng tổng hợp ký hiệu toán học thống nhất xuyên suốt báo cáo (từ Mục 3 của tài liệu này).
- **Hình/Bảng**:
  - **Bảng 1 (`tab:notation`)**: Bảng ký hiệu toán học dùng chung.
- **Trích dẫn**: `reif1979complexity`, `hopcroft1984complexity`, `karaman2011sampling`.

---

### Phần 3 — Algorithms *(Các thuật toán & Thiết kế cài đặt)*
*(Chia thành 3 tiểu mục độc lập theo 3 module lõi, không chồng chéo)*

#### 3.1. Cấu trúc dữ liệu cốt lõi: `kd-tree` và `Tree` *(Khiêm)*
- **Phụ trách**: **Khiêm** (`sections/khiem.tex`, part `algo_ds`)
- **Nội dung chính**:
  - **Cấu trúc `KdTree<D>`** (FR-1.1, FR-1.2): biểu diễn tĩnh trên mảng phẳng (`std::vector`), luân phiên trục phân chia theo độ sâu (`depth % D`), thao tác `nearest(q)` và `near(q, r_n)` dùng bình phương khoảng cách $L_2$ với điều kiện cắt tỉa nhánh xa `(q[a] - node[a])^2 < best^2` (hoặc $\le r_n^2$).
  - **Cơ chế chèn động & tái cân bằng định kỳ (`periodic rebuild`)**: phân tích lý do cây chèn trực tuyến dễ lệch độ sâu; cơ chế rebuild toàn cây bằng `std::nth_element` khi kích thước hoặc độ sâu vượt ngưỡng để duy trì độ sâu $O(\log n)$ với chi phí chèn khấu hao (*amortized*) $O(\log^2 n)$ hoặc $O(\log n)$ theo lịch rebuild cấp số nhân.
  - **Cấu trúc `Tree<D>`** (FR-1.3): lưu `parent`, danh sách `children`, và chi phí tích lũy từ gốc $g(v)$; thao tác `changeParent(v, new_parent, edge_cost)` cập nhật quan hệ cha–con và lan truyền độ lệch $\Delta g$ xuống toàn bộ cây con bằng duyệt DFS không đệ quy, bảo toàn bất biến $g(u) = g(\text{parent}(u)) + \|u - \text{parent}(u)\|_2$ và không tạo chu trình.
- **Hình/Bảng**:
  - *(Tuỳ chọn)* Sơ đồ minh hoạ `changeParent` lan truyền $\Delta g$ xuống cây con hoặc mã giả ngắn gọn của `nearRec`/`changeParent`.
- **Trích dẫn**: `bentley1975kdtree`.

#### 3.2. Kiểm tra va chạm chính xác & Bộ lấy mẫu Informed (`HyperellipsoidSampler`) *(Vương)*
- **Phụ trách**: **Vương** (`sections/vuong.tex`, part `algo_sampling`)
- **Nội dung chính**:
  - **Bộ kiểm tra va chạm chính xác (`CollisionChecker<D>`, FR-2)**: kiểm tra trạng thái `isValid(q)` trên hộp AABB $d$-chiều và kiểm tra đoạn thẳng `isMotionValid(q_1, q_2)` bằng thuật toán **Kay–Kajiya / Slab Test** chính xác (không rời rạc hoá đoạn thẳng nên không bỏ sót khe hẹp hay góc vật cản); tính khoảng cách tối thiểu tới biên/hộp cho `clearance`; cơ chế bộ đếm `collision_checks` (tách bạch với `clearance` để không làm sai lệch phép đo).
  - **Bộ lấy mẫu đều & Lấy mẫu trực tiếp trong Hyperellipsoid (`HyperellipsoidSampler<D>`, FR-3)**:
    - Giai đoạn chưa có lời giải ($c_{\text{best}} = \infty$): lấy mẫu đều trong $X$ kết hợp *goal bias* $p_{\text{goal}}$.
    - Giai đoạn đã có lời giải ($c_{\text{best}} < \infty$): trình bày **Thuật toán 2** (Gammell et al., 2014) — tính tâm $x_{\text{center}} = (x_{\text{start}} + x_{\text{goal}})/2$, ma trận xoay $C$ từ phân rã SVD của $M = a_1 \mathbf{1}_1^\top$ (xử lý định thức để bảo đảm $C \in SO(d)$), ma trận tỉ lệ đường chéo $L = \text{diag}(c_{\text{best}}/2, \sqrt{c_{\text{best}}^2 - c_{\text{min}}^2}/2, \dots)$, lấy mẫu đều trong quả cầu đơn vị $d$-chiều $x_{\text{ball}}$ (chuẩn hoá vector Gaussian $\mathcal{N}(0, I_d)$ nhân $u^{1/d}$), biến đổi $x_{\text{rand}} = C L x_{\text{ball}} + x_{\text{center}}$ kèm kiểm tra biên $X$ (*rejection* ngoài biên) và xử lý ca suy biến $c_{\text{best}} \approx c_{\text{min}}$ (tránh `NaN`).
  - **Minh hoạ trực quan (AS12)**: mô tả quá trình cây mở rộng, rewire và elip co lại theo $c_{\text{best}}$ qua ảnh tĩnh trích từ animation.
- **Hình/Bảng**:
  - **Thuật toán 1 (`alg:hyperellipsoid`)**: Mã giả `HyperellipsoidSampler::sample` (Thuật toán 2, Gammell et al. 2014).
  - **Hình 1 (`fig:as12_demo`)**: Ảnh minh hoạ 2 khung (`results/raw/as12/c1_a_informed_seed7.png` và `results/raw/as12/c2_w06_informed_seed7.png` — *sẽ copy/symlink vào `report/figures/` vì `results/raw/` nằm ngoài Git hoặc render lại trực tiếp vào `report/figures/`*).
- **Trích dẫn**: `gammell2014informed`.

#### 3.3. Thuật toán RRT\*, Informed RRT\* & Lựa chọn thiết kế / Tham số *(Long)*
- **Phụ trách**: **Long** (`sections/long.tex`, part `algo_rrtstar`)
- **Nội dung chính**:
  - **Mã giả đầy đủ RRT\* và Informed RRT\*** (FR-4.1, FR-4.2): vòng lặp `Sample` $\to$ `Nearest` $\to$ `Steer(η)` $\to$ `isMotionValid` $\to$ `Near(r_n)` $\to$ `ChooseParent` $\to$ `InsertNode` $\to$ `Rewire` $\to$ cập nhật tập nối đích & $c_{\text{best}}$ $\to$ cập nhật `sampler.setCost(c_best)`.
  - **Các lựa chọn thiết kế kỹ thuật (từ `include/imp/rrt_star.hpp`)**:
    - Công thức bán kính kết nối $r_n = \min\{\gamma (\log n / n)^{1/d}, \eta\}$ với $\gamma = \text{gamma\_factor} \cdot \gamma^*$, trong đó $\gamma^* = (2(1+1/d))^{1/d} (\lambda(X)/\zeta_d)^{1/d}$ dùng cận trên $\lambda(X) \ge \lambda(X_{\text{free}})$ (tránh sai lệch khi vật cản chồng lấn, tương tự BIT\* §V).
    - Cơ chế nối đích (không chèn $x_{\text{goal}}$ vào `kd-tree`; kiểm tra ứng viên trong bán kính $\eta$ và tính lại $c_{\text{best}}$ sau mỗi lần `Rewire`).
    - Cài đặt chung một khung có cờ `informed` và `rewire` (phục vụ ablation); không thực hiện *tree pruning* (giải thích ảnh hưởng đến bộ nhớ và tính đơn giản, giữ nguyên đảm bảo AO).
    - Điều kiện dừng linh hoạt theo ngân sách thời gian / vòng lặp / `collision_checks` và tạm dừng đồng hồ khi tính `pathMetrics` & ghi log.
  - **Quy trình tinh chỉnh tham số trên tập `scenes/tune/` (AS14)**:
    - Không gian tham số đã thử nghiệm (`eta`, `gamma_factor`, `goal_bias`, `time_ms` trên 6 scene `tune/`, tách biệt tuyệt đối với `test/`).
    - Lý giải bộ tham số được chốt (`scripts/as14_selected.py`): $\eta = 2.0$, $\text{gamma\_factor} = 1.1$, $p_{\text{goal}} = 0.2$ (đặc biệt chỉ ra `goal_bias = 0` làm tỷ lệ giải 4D giảm xuống `0/3`, còn `0.2` giúp 4D đạt `3/3` và cải thiện median cost từ `127.54` xuống `118.11`), ngân sách `2000 ms` (2D) và `5000 ms` (3D/4D).
- **Hình/Bảng**:
  - **Thuật toán 2 (`alg:informed_rrt_star`)**: Mã giả thống nhất RRT\* / Informed RRT\*.
  - **Bảng 2 (`tab:as14_tuning`)**: Tóm tắt không gian tham số đã thử nghiệm và cấu hình chốt (trích từ `results/tables/as14_summary.csv` & `scripts/as14_selected.py`).
- **Trích dẫn**: `karaman2011sampling`, `gammell2014informed`, `gammell2015bitstar`.

---

### Phần 4 — Algorithm Analysis *(Phân tích lý thuyết & Kiểm chứng độ phức tạp)*
*(Phủ đủ 4 trọng tâm SRS §5.1 và 4 mục phân tích lý thuyết §5.2.2–5.2.4)*

#### 4.1. Bán kính $r_n \to O(\log n)$ láng giềng & Độ phức tạp thời gian / bộ nhớ *(Khiêm)*
- **Phụ trách**: **Khiêm** (`sections/khiem.tex`, part `analysis_complexity`)
- **Nội dung chính**:
  - **Chứng minh số láng giềng kỳ vọng $k = O(\log n)$ (SRS 5.1.3)**:
    - Từ bán kính $r_n = \min\{\gamma (\log n / n)^{1/d}, \eta\}$, thể tích siêu cầu truy vấn là $\lambda(B_{r_n}) = \zeta_d r_n^d \le \zeta_d \gamma^d \frac{\log n}{n}$.
    - Dưới phân bố đều trên $X_{\text{free}}$, xác suất một đỉnh rơi vào $B_{r_n}$ là $\lambda(B_{r_n}) / \lambda(X_{\text{free}})$, suy ra kỳ vọng số láng giềng $\mathbb{E}[|X_{\text{near}}|] = n \cdot \frac{\zeta_d r_n^d}{\lambda(X_{\text{free}})} = O(\log n)$ (và bằng cận Chernoff, $|X_{\text{near}}| = O(\log n)$ với xác suất cao).
  - **Phân tích độ phức tạp thời gian mỗi vòng lặp & tổng sau $n$ vòng lặp (SRS 5.2.3)**:
    - Phân tách từng bước trong vòng lặp (`Sample`, `Nearest`, `Steer`, `isMotionValid`, `Near`, `ChooseParent`, `Insert`, `Rewire` + `changeParent`, `Rebuild`): so sánh **trường hợp trung bình** vs **trường hợp xấu nhất (worst-case)**.
    - Chỉ rõ điểm khác biệt giữa lý thuyết ($O(\log n)$ mỗi vòng lặp với cây cân bằng) và thực tế: `kd-tree` trong chiều cao $d$ chịu hệ số ẩn $O(2^d)$ (worst-case truy vấn $O(n^{1-1/d})$ hoặc $O(n)$), `changeParent` worst-case $O(n)$ khi đổi cha gần gốc, và `isMotionValid` tốn $O(M \cdot d)$ với $M$ là số hộp AABB.
  - **Độ phức tạp bộ nhớ**: $O(n \cdot d)$ cho tập tọa độ đỉnh trong `KdTree` và `Tree` + $O(M \cdot d)$ cho danh sách vật cản.
- **Hình/Bảng**:
  - **Bảng 3 (`tab:complexity`)**: Bảng độ phức tạp thời gian (trung bình vs xấu nhất) và bộ nhớ của từng thao tác trong một vòng lặp.
- **Trích dẫn**: `karaman2011sampling`, `bentley1975kdtree`.

#### 4.2. Kiểm chứng thực nghiệm độ phức tạp: Đồ thị log–log & CPU Profiling *(Khiêm)*
- **Phụ trách**: **Khiêm** (`sections/khiem.tex`, part `analysis_profiling`)
- **Nội dung chính**:
  - **Phân tích đồ thị log–log runtime theo số nút $n$ (SRS 5.2.4)**:
    - Đối chiếu thời gian trung bình mỗi vòng lặp theo $n$ trên các chiều $d=2,3,4$ với đường tham chiếu $O(\log n)$ từ `results/figures/runtime_loglog.pdf`; giải thích độ dốc tăng khi lên 3D/4D và tác động của mật độ cục bộ trong elip informed.
  - **Kết quả CPU Profiling bằng `perf` trên C1/C2/C3 (SRS 5.2.4, AS15)**:
    - Cấu hình đo: `informed_rrt_star`, `seed=0`, `time_ms=10000`, Release `-O3 -g -fno-omit-frame-pointer`, `perf record -e cpu-clock -F 999 --call-graph fp` (trích từ `results/profiling/README.md`).
    - Phân tích sự dịch chuyển điểm nghẽn theo lớp bài toán:
      - `KdTree` chi phối toàn cục và tăng vọt theo chiều $d$: **36.79%** (C1, `168k` nút) $\to$ **38.57%** (C2, `427k` nút) $\to$ **72.72%** (C3 4D, `807k` nút). Đặc biệt `nearestRec` nhảy từ **3.19%** (C1) lên **45.02%** (C3 4D) — bằng chứng thực nghiệm trực tiếp của *curse of dimensionality* trên `kd-tree`.
      - `Tree::changeParent` tăng ~3.2× ở khe hẹp C2 (**10.10%** self vs **3.19%** ở C1) do `Rewire` liên tục quanh miệng khe.
      - `CollisionChecker::isMotionValid` chỉ chiếm **< 0.5%–2.03%** trên AABB 2D–4D (tương phản rõ với bài toán robot nhiều khớp ở Phần 6).
      - Phát hiện phụ về hạ tầng đo: `BenchmarkControl::beforeValidation` (`__vdso_clock_gettime`) chiếm **34.61%** inclusive ở C1 và **22.47%** ở C2 do gọi kiểm tra đồng hồ trước phép lọc chi phí trong vòng lặp `Rewire` (dẫn sang hướng cải tiến ở §6).
- **Hình/Bảng**:
  - **Hình 2 (`fig:runtime_loglog`)**: `results/figures/runtime_loglog.pdf`.
  - **Bảng 4 (`tab:profiling_summary`)**: Bảng tổng hợp CPU profiling C1 (`c1_b`), C2 (`c2_w02`), C3 (`c3_4d_a`) — Self % & Inclusive % của các hàm nóng (`KdTree::nearRec`, `KdTree::nearestRec`, `Tree::changeParent`, `CollisionChecker`, `HyperellipsoidSampler`, `beforeValidation`) trích từ `results/profiling/README.md`.

#### 4.3. Chứng minh tập Informed & Phân tích hiệu ứng số chiều $d$ *(Vương)*
- **Phụ trách**: **Vương** (`sections/vuong.tex`, part `analysis_informed`)
- **Nội dung chính**:
  - **Định lý 1 — Tính bao phủ của tập Informed $X_{\hat{f}}$ (SRS 5.1.1)**:
    - Định nghĩa heuristic chấp nhận được (*admissible*) $\hat{f}(x) = \|x - x_{\text{start}}\|_2 + \|x_{\text{goal}} - x\|_2 \le f(x)$.
    - Chứng minh đầy đủ bằng bất đẳng thức tam giác Euclid: với mọi quỹ đạo $\sigma$ đi qua $x$ có chi phí $c(\sigma) < c_{\text{best}}$, ta có $\|x - x_{\text{start}}\|_2 + \|x_{\text{goal}} - x\|_2 \le c(\sigma) < c_{\text{best}}$, tức $x \in X_{\hat{f}}$ (nằm trong phần trong của *prolate hyperspheroid* bán trục lớn $a = c_{\text{best}}/2$, bán trục nhỏ $b = \sqrt{c_{\text{best}}^2 - c_{\text{min}}^2}/2$).
    - Hệ quả: loại bỏ hoàn toàn việc lấy mẫu ngoài $X_{\hat{f}}$ không bao giờ đánh mất bất kỳ nghiệm cải thiện nào (bảo toàn *asymptotic optimality*).
  - **Phân tích hiệu ứng số chiều $d$ (SRS 5.1.2)**:
    - Dẫn xuất thể tích Lebesgue của hyperellipsoid $d$-chiều:
      $$\lambda(X_{\hat{f}}) = \frac{\pi^{d/2}}{\Gamma(d/2 + 1)} \cdot \frac{c_{\text{best}}(c_{\text{best}}^2 - c_{\text{min}}^2)^{(d-1)/2}}{2^d}$$
    - Xác suất một mẫu đều trên $X$ rơi vào tập informed: $P(d) = \lambda(X_{\hat{f}}) / \lambda(X)$.
    - Tính minh hoạ số học với chính kích thước bài toán C3 ($X = [0,100]^d$, $c_{\text{min}} = 70$, $c_{\text{best}} \in \{75, 85, 100\}$) cho $d = 2, 3, 4$ (và ngoại suy $d = 7$) để chứng minh xác suất rơi vào tập hữu ích suy giảm theo cấp số nhân theo $d$, giải thích vì sao RRT\* lấy mẫu đều bị suy giảm tốc độ hội tụ ở 3D–4D còn Informed RRT\* giữ được ưu thế.
- **Hình/Bảng**:
  - **Bảng 5 (`tab:dim_probability`)** *(hoặc biểu đồ tính giải tích)*: Giá trị $\lambda(X_{\hat{f}})$ và $P = \lambda(X_{\hat{f}})/\lambda(X)$ theo $d = 2, 3, 4, 7$ ứng với tham số scene C3.
- **Trích dẫn**: `gammell2014informed`.

#### 4.4. Tính đúng đắn, Bất biến vòng lặp & PC vs AO *(Long)*
- **Phụ trách**: **Long** (`sections/long.tex`, part `analysis_correctness`)
- **Nội dung chính**:
  - **Tính đúng đắn & Bất biến vòng lặp (SRS 5.2.2)**:
    - Phát biểu và chứng minh theo quy nạp 4 bất biến được duy trì sau mỗi vòng lặp của `RRTStar::solve`:
      1. *Tính hợp lệ không gian*: mọi đỉnh $v \in V$ thoả `isValid(v)` và mọi cạnh $(u, v) \in E$ thoả `isMotionValid(u, v) = true` (nằm trọn trong $X_{\text{free}}$).
      2. *Tính chất cây không chu trình*: $T = (V, E)$ là cây có gốc $x_{\text{start}}$, mỗi nút $v \neq x_{\text{start}}$ có duy nhất một cha; trong `Rewire`, điều kiện $g(x_{\text{new}}) + \|x_{\text{new}} - v\|_2 < g(v)$ đảm bảo $v$ không thể là tổ tiên của $x_{\text{new}}$, nên không bao giờ tạo chu trình.
      3. *Nhất quán chi phí*: $g(v)$ luôn bằng tổng độ dài cạnh dọc đường đi duy nhất từ $x_{\text{start}}$ tới $v$ (nhờ `changeParent` lan truyền $\Delta g$).
      4. *Tính đơn điệu của $c_{\text{best}}$*: $c_{\text{best}}^{(t+1)} \le c_{\text{best}}^{(t)}$ và nếu $c_{\text{best}} < \infty$ thì tồn tại đường đi hợp lệ từ $x_{\text{start}}$ tới $x_{\text{goal}}$ có độ dài đúng bằng $c_{\text{best}}$.
    - Điều kiện dừng (ngân sách thời gian / vòng lặp / kiểm tra va chạm) và loại đảm bảo (dừng hữu hạn luôn trả lời giải hợp lệ hoặc báo chưa tìm thấy lời giải).
  - **Phân biệt *Probabilistic Completeness* (PC) và *Asymptotic Optimality* (AO) (SRS 5.1.4)**:
    - Đối chiếu công thức toán học:
      - PC: $\lim_{n \to \infty} \mathbb{P}(\text{tồn tại đường đi trong } T_n \text{ tới } X_{\text{goal}}) = 1$ (đạt ở RRT và RRT-Connect, nhưng RRT hội tụ hầu chắc chắn tới nghiệm **không tối ưu**, Theorem 10 Karaman & Frazzoli 2011).
      - AO (hay ASAO): $\mathbb{P}(\lim_{n \to \infty} Y_n^* = c^*) = 1$ (đạt ở RRT\* và Informed RRT\* nhờ hai điều kiện then chốt: chọn cha tối ưu + `Rewire`, và tốc độ thu hẹp $r_n \ge \gamma^* (\log n / n)^{1/d}$ với $\gamma^* > \gamma^*_{\text{RRT*}}$ theo Theorem 38).
    - Nêu rõ sự đánh đổi trong thực tế: RRT-Connect không phải *anytime* tối ưu nhưng tìm nghiệm đầu rất nhanh, trong khi RRT\*/Informed RRT\* tiếp tục cải thiện chi phí về $c^*$.
- **Hình/Bảng**:
  - **Bảng 6 (`tab:pc_vs_ao`)**: So sánh đối chiếu RRT / RRT-Connect vs RRT\* vs Informed RRT\* (PC, AO, anytime, vùng lấy mẫu, vai trò `Rewire`).
- **Trích dẫn**: `karaman2011sampling`, `gammell2014informed`, `kuffner2000rrtconnect`.

---

### Phần 5 — Experiments *(Thực nghiệm & Phân tích kết quả)*
*(Bảo phụ trách Thiết kế thực nghiệm, Baseline, Tái lập & Ablation; Hoàng phụ trách Kết quả thống kê, Kiểm định, Optimality Gap & Đối chiếu paper)*

#### 5.1. Bộ bài toán Benchmark (3 lớp) & Quy trình công bằng / Tái lập *(Bảo)*
- **Phụ trách**: **Bảo** (`sections/bao.tex`, part `exp_setup`)
- **Nội dung chính**:
  - **3 lớp bài toán & tách tập `tune/` vs `test/` (FR-6)**:
    - **C1 (Cluttered 2D)**: 3 scene test (`c1_a`, `c1_b`, `c1_c`: 45, 60, 75 hộp; 2 scene tune).
    - **C2 (Narrow Passage 2D)**: 3 mức khe hẹp (`c2_w12`, `c2_w06`, `c2_w02`: độ rộng $w = 12, 6, 2$ lệch trục $y=70$; 1 scene tune $w=6$).
    - **C3 (High-Dimensional 2D/3D/4D)**: 6 scene test (`c3_2d_a/b`, `c3_3d_a/b`, `c3_4d_a/b`: 16 hộp chiếm đúng 16% thể tích $X$, khoảng cách thẳng $c_{\text{min}} = 70$; 3 scene tune).
  - **Baseline `OMPL RRT-Connect` & Đảm bảo công bằng (FR-5, NFR-2)**:
    - Dùng `MotionValidator` tuỳ chỉnh gọi chung `CollisionChecker::isMotionValid` và cùng bộ đếm `collision_checks`, cùng `range = η = 2.0`, tắt *path simplification*, cùng ngân sách thời gian (`2000 ms` cho 2D, `5000 ms` cho 3D/4D).
    - 1 process/run độc lập (đảm bảo `ompl::RNG::setSeed` sạch và đo chính xác `peak_memory_kb` qua `VmHWM`), tạm dừng đồng hồ khi tính `pathMetrics`/ghi CSV, lặp đủ **50 seed (0–49)** $\times$ 3 planner $\times$ 12 scene = **1.800 run chính** + **350 run ablation** = **2.150 run**.
  - **Môi trường phần cứng & Tính tái lập (NFR-1, NFR-2)**:
    - Ghi rõ cấu hình máy chạy & tái lập (trích từ `docs/acceptance-phase1.md`: Intel Core Ultra 7 155H, 16 GB RAM, Ubuntu 22.04 Docker `imp-dev`, GCC 11.4.0 `-O3 -std=c++17`, Eigen 3.4.0, OMPL 1.5.2, Python 3.10.12).
    - Quy trình tái lập 1 lệnh (`bash scripts/reproduce_all.sh --full`, thời gian tái lập sạch 1h 20m 30s, xác minh `verify_phase1.py --strict` PASS 5/5 tiêu chí, checksum SHA-256 dataset `as13-official-data-ff25a8e.tar.gz`, tương thích Planner Arena `.db`).
- **Hình/Bảng**:
  - **Bảng 7 (`tab:benchmark_scenes`)**: Tổng quan 12 scene `test/` và 6 scene `tune/` (lớp, chiều $d$, số vật cản / độ rộng khe, ngân sách thời gian, $c^*$).
  - **Bảng 8 (`tab:hardware_env`)**: Bảng cấu hình phần cứng, phần mềm và tham số cố định cho toàn bộ thực nghiệm.

#### 5.2. Phân tích Ablation (SRS 5.2.5) *(Bảo)*
- **Phụ trách**: **Bảo** (`sections/bao.tex`, part `exp_ablation`)
- **Nội dung chính**:
  - Thiết kế OFAT (*One-Factor-At-a-Time*) cho `informed_rrt_star` trên `c1_b` (50 seed/cấu hình, 2000 ms): cấu hình tham chiếu (`gamma_factor = 1.1`, `goal_bias = 0.2`, `rewire = ON`) so với 6 biến thể: `gamma_factor` $\in \{0.5, 2.0, 4.0\}$, `goal_bias` $\in \{0, 0.05\}$, và `no_rewire`.
  - Phân tích kết quả định lượng (kèm $p$-value Mann–Whitney U từ `as11_mann_whitney.csv`):
    - **Tắt `Rewire` (`ablation_no_rewire`)**: chi phí tăng mạnh và có ý nghĩa thống kê ($70.930$ vs $70.833$, $p = 7.07 \times 10^{-18}$), smoothness xấu đi ~8.2× ($0.360$ vs $0.044$), bộ nhớ và số nút tăng ~3× do không tối ưu lại cây hiện có.
    - **Hệ số $\gamma$**: $\gamma = 0.5$ (dưới ngưỡng lý thuyết $\gamma^*$) cho chi phí xấu hơn rõ rệt ($70.835$ vs $70.833$, $p = 9.37 \times 10^{-11}$) và smoothness kém hơn ($0.068$ vs $0.044$); tăng $\gamma$ lên $2.0, 4.0$ bị chặn bởi $\eta = 2.0$ nên giảm nhẹ số nút mở rộng nhưng không cải thiện thêm chi phí so với $1.1$.
    - **Goal bias**: giảm từ $0.2 \to 0.05 \to 0$ làm thời gian tới lời giải đầu tăng gấp ~5.4× ($0.125 \text{ ms} \to 0.202 \text{ ms} \to 0.673 \text{ ms}$, $p = 3.11 \times 10^{-14}$), trong khi chi phí cuối gần như không đổi ($p = 0.091$).
- **Hình/Bảng**:
  - **Hình 3 (`fig:ablation`)**: `results/figures/c1_b_ablation.pdf`.
  - **Bảng 9 (`tab:ablation_summary`)**: Tóm tắt 7 cấu hình ablation (median/IQR chi phí, thời gian lời giải đầu, smoothness, collision checks, peak memory, $p$-value so với reference).

#### 5.3. Kết quả thực nghiệm cốt lõi theo 3 lớp bài toán *(Hoàng)*
- **Phụ trách**: **Hoàng** (`sections/hoang.tex`, part `exp_results`)
- **Nội dung chính**:
  - **Tỷ lệ thành công & Thời gian tới lời giải đầu**: báo cáo success rate (100% với Clopper–Pearson 95% CI $[0.929, 1.000]$ trên cả 12 scene), phân tích `first_solution_ms` (median + IQR) giữa 3 planner (đặc biệt độ trễ tăng khi khe hẹp thu từ `w12` $\to$ `w06` $\to$ `w02` và khi chiều tăng 2D $\to$ 4D).
  - **Đường cong hội tụ chi phí theo thời gian (`cost-time`) & Chất lượng quỹ đạo**:
    - Phân tích theo từng lớp C1, C2, C3: Informed RRT\* luôn đạt chi phí thấp hơn và độ trơn (*smoothness*) tốt hơn rõ rệt so với RRT\* và OMPL RRT-Connect.
    - Nhấn mạnh **tác động của số chiều $d$ ở C3**: ở 2D, chênh lệch chi phí giữa Informed RRT\* và RRT\* nhỏ (~0.1%); lên 3D (`c3_3d_a/b`), chênh lệch nới rộng mạnh (**76.33** vs **81.22**, smoothness **1.64** vs **11.55**); lên 4D (`c3_4d_a/b`), ngân sách 5 s vẫn còn khắt khe nhưng Informed RRT\* vẫn giảm bộ nhớ đỉnh ~40% (`146.8 MB` vs `241.6 MB`) và cải thiện chi phí/smoothness.
    - Nhận xét **đánh đổi *clearance* vs độ dài đường đi**: vì tối ưu độ dài Euclid kéo quỹ đạo ép sát góc vật cản nên `clearance` của RRT\*/Informed RRT\* nhỏ hơn OMPL RRT-Connect.
    - So sánh chi phí tài nguyên: `peak_memory_kb`, `collision_checks`, `nodes_expanded` giữa 3 thuật toán (OMPL RRT-Connect dừng ngay khi có nghiệm nên chỉ tốn ~9 MB RAM và vài trăm collision checks; Informed RRT\* tiết kiệm 35%–70% RAM và số nút so với RRT\* nhờ tập trung lấy mẫu trong elip).
- **Hình/Bảng**:
  - **Bảng 10 (`tab:main_summary`)**: Bảng tổng hợp rút gọn 12 scene × 3 planner (Success rate, `first_solution_ms` median [IQR], `best_cost` median [IQR] và mean ± CI95, `peak_memory_kb`).
  - **Bảng 11 (`tab:quality_metrics`)**: Bảng chỉ số chất lượng & tài nguyên đại diện (`clearance`, `smoothness`, `collision_checks`, `nodes_expanded`).
  - **Hình 4 (`fig:c1_c2_curves`)**: Đồ thị ghép `cost_time` (và/hoặc `success_time`) đại diện cho C1 (`c1_b_cost_time.pdf`) và C2 (`c2_w02_cost_time.pdf`, `c2_w02_success_time.pdf`).
  - **Hình 5 (`fig:c3_dim_curves`)**: Đồ thị ghép `cost_time` cho C3 qua 3 chiều (`c3_2d_a_cost_time.pdf`, `c3_3d_a_cost_time.pdf`, `c3_4d_a_cost_time.pdf`). *(Các hình còn lại trong 34 PDF đặt ở Phụ lục nếu cần.)*

#### 5.4. Kiểm định thống kê Mann–Whitney U & Optimality Gap so với $c^*$ (SRS 5.2.6) *(Hoàng)*
- **Phụ trách**: **Hoàng** (`sections/hoang.tex`, part `exp_stats_gap`)
- **Nội dung chính**:
  - **Kiểm định phi tham số Mann–Whitney U (NFR-2)**:
    - Lý do chọn Mann–Whitney U hai phía (các run độc lập giữa planner, phân bố chi phí/thời gian lệch, xử lý tự nhiên giá trị `inf` qua thứ hạng).
    - Trình bày các cặp so sánh chính (`informed_rrt_star` vs `rrt_star`, `informed_rrt_star` vs `ompl_rrtconnect`, `rrt_star` vs `ompl_rrtconnect`) trên 12 scene: xác nhận ưu thế chi phí của Informed RRT\* trên hầu hết scene với $p < 10^{-17}$ (và phân tích trung thực trường hợp 4D nếu $p$-value lớn hơn hoặc chênh lệch nhỏ hơn).
  - **Optimality Gap trên 8 scene 2D (SRS 5.2.6)**:
    - Tóm tắt ngắn cách tính $c^*$ chính xác bằng Visibility Graph + Dijkstra (`imp_optimal`, nới góc $\varepsilon = 10^{-6} \cdot \text{size}(X)$, dùng chung `CollisionChecker`).
    - Phân tích bảng và đồ thị gap $\text{Gap} = (c_{\text{alg}} - c^*)/c^*$:
      - `informed_rrt_star`: median gap chỉ **0.008% – 0.081%** (`7.75e-5` đến `8.07e-4`) trên cả 8 scene 2D!
      - `rrt_star`: median gap **0.086% – 0.243%** (lớn gấp ~3–11× so với Informed RRT\*).
      - `ompl_rrtconnect`: median gap **19.8% – 33.4%** (không hội tụ tối ưu).
  - **Đối chiếu với kết quả trong các paper gốc**:
    - So sánh xu hướng hội tụ và hiệu ứng chiều $d$ với Karaman & Frazzoli (2011) và Gammell et al. (2014); giải thích các khác biệt (dùng hộp AABB + slab test tốc độ cao thay vì kiểm tra va chạm robot khớp phức tạp; không prune cây; dùng `goal_bias = 0.2`).
- **Hình/Bảng**:
  - **Bảng 12 (`tab:mann_whitney_main`)**: Tóm tắt $U$ và $p$-value Mann–Whitney U cho 12 scene chính (trích từ `results/tables/as11_mann_whitney.csv`).
  - **Bảng 13 (`tab:optimality_gap`)**: Bảng optimality gap trên 8 scene 2D (từ `results/tables/as11_optimality_gap.tex` — lọc phần `main`).
  - **Hình 6 (`fig:gap_curves`)**: Đồ thị hội tụ optimality gap theo thời gian cho các scene đại diện (`c1_b_gap.pdf`, `c2_w02_gap.pdf`, `c3_2d_a_gap.pdf`).
- **Trích dẫn**: `mann1947test`, `clopper1934ci`, `karaman2011sampling`, `gammell2014informed`.

---

### Phần 6 — Extensions / Improvements *(Mở rộng & Hướng cải tiến)*
*(Bao gồm Phần mở rộng Bonus FR-8 và Cải tiến kỹ thuật rút ra từ profiling AS15)*

#### 6.1. Thiết kế phần mở rộng: FCIT\* trên Panda 7-DoF với VAMP & Bộ đo Collision Checking *(Bảo)*
- **Phụ trách**: **Bảo** (`sections/bao.tex`, part `ext_setup`)
- **Nội dung chính**:
  - **Động lực liên kết với Phần I**: Trong 2D–4D AABB (§4.2), kiểm tra va chạm rất nhẹ (< 2%) còn `KdTree` chiếm tới 72.7% ở 4D; ngược lại trên cánh tay robot 7-DoF (Panda), bài toán có cả *forward kinematics + collision checking* (FK+CC) nặng lẫn tìm láng giềng gần nhất. VAMP giải quyết FK+CC bằng SIMD (AVX2/BMI2) và FCIT\* loại bỏ cấu trúc *nearest-neighbor* để tìm kiếm đồ thị đầy đủ.
  - **Phạm vi "tái hiện thực nghiệm" (minh bạch học thuật)**: nêu rõ phần kế thừa từ VAMP v0.6.4 (ghim commit `8fd768f9`, không tự cài lại FCIT\*) và phần nhóm tự viết (patch profiler `VAMP_CC_PROFILE` bọc `validate_vector` & `fcit.hh`, harness `imp_bonus_bench`, script chuyển `.prob` & đối chiếu C++/Python, script đo overhead ON/OFF).
  - **Quyết định GO/NO-GO & Thiết lập thực nghiệm Panda**:
    - *Nếu GO*: 3 môi trường MotionBenchMaker (`table_pick`, `bookshelf_small`, `cage`) $\times$ 5 bài $\times$ 3 planner (`vamp_fcit`, `vamp_aorrtc`, `vamp_rrtc`) $\times$ 50 seed, timeout 10 s / 100 s, tắt simplification, đo lời giải đầu tiên và phương pháp đo **overhead của bộ đo** (so median ON/OFF; hiệu chỉnh nếu > 10%).
    - *Nếu NO-GO*: trình bày trung thực bằng chứng kỹ thuật từ `bonus/SPIKE.md` (ví dụ ràng buộc tập lệnh x86-64-v3 AVX2/BMI2 trên máy thực nghiệm), các kết quả spike đã đạt được (build/test AS19 thành công, `table_pick` Python spike 99/99) và lý do dừng thí nghiệm mở rộng.
- **Hình/Bảng**:
  - *(Nếu GO)* **Bảng 14 (`tab:bonus_overhead`)**: Kết quả đo overhead ON/OFF của bộ đo `VAMP_CC_PROFILE`.

#### 6.2. Kết quả thực nghiệm mở rộng Panda 7-DoF & Đối chiếu paper FCIT\* *(Hoàng — chỉ điền đầy đủ khi GO)*
- **Phụ trách**: **Hoàng** (`sections/hoang.tex`, part `ext_results`)
- **Nội dung chính**:
  - *Nếu GO*:
    - Bảng kết quả theo bố cục **Table I** của paper FCIT\* (Wilson et al., 2025): tỷ lệ thành công %, median thời gian lời giải đầu, median chi phí theo planner $\times$ môi trường (`table_pick`, `bookshelf_small`, `cage`), kèm kiểm định Mann–Whitney U giữa FCIT\* và AORRTC / RRTC.
    - Biểu đồ tỷ trọng thời gian kiểm tra va chạm `cc_fraction` (median + IQR) và CDF tỷ lệ giải được theo thời gian; thảo luận vì sao `cc_fraction` khác biệt giữa FCIT\*, AORRTC và RRTC.
    - Đối chiếu xu hướng với paper FCIT\* và giải thích chênh lệch (tập con 5 bài/môi trường, bộ sinh ngẫu nhiên XORShift so với Halton, cấu hình CPU).
  - *Nếu NO-GO*: Mục này được lược gọn thành 1 đoạn tóm tắt trạng thái dừng theo quy tắc Master Plan mục 6 ("Làm độc lập"), không trình bày như kết quả thí nghiệm hoàn thành.
- **Hình/Bảng** *(khi GO)*:
  - **Bảng 15 (`tab:panda_results`)**: Kết quả Panda 7-DoF (theo Tbl. I paper FCIT\*) + $p$-value Mann–Whitney U.
  - **Hình 7 (`fig:panda_cc_fraction`)**: Biểu đồ `cc_fraction` (median + IQR) & CDF thời gian giải.
- **Trích dẫn**: `wilson2025fcitstar`, `thomason2024vamp`, `chamzas2022motionbenchmaker`, `strub2022aitstar`.

#### 6.3. Đề xuất cải tiến kỹ thuật cho hệ thống lõi *(Khiêm — ngắn gọn)*
- **Phụ trách**: **Khiêm** (`sections/khiem.tex`, part `ext_core_improvements`)
- **Nội dung chính**:
  - Rút ra trực tiếp từ bằng chứng profiling §4.2:
    1. Lọc điều kiện chi phí `cost + eps < tree.cost(candidate)` trước khi gọi `beforeValidation()` (`steady_clock::now()`) trong vòng lặp `Rewire` để loại bỏ phần lớn 22%–34% overhead đọc đồng hồ ở 2D.
    2. Tối ưu `Tree::changeParent` bằng `swap-and-pop` trên `children_` và tái sử dụng buffer DFS thay vì cấp phát `std::vector` cục bộ (giảm điểm nóng 10.1% ở C2).
    3. Thêm *tree pruning* cho Informed RRT\* để giảm kích thước cây $n$ (giảm RAM và chi phí `KdTree` ở 4D) và xem xét thuật toán theo lô (*BIT\**) cho không gian nhiều chiều.

---

### Phần 7 — Conclusion & Limitations *(Kết luận & Hạn chế)*
- **Phụ trách**: **Khiêm** chủ trì tổng hợp (`sections/khiem.tex`, part `conclusion`), cả nhóm rà soát
- **Nội dung chính**:
  - Tổng kết các phát hiện chính (lý thuyết $\leftrightarrow$ thực nghiệm): Informed RRT\* đạt optimality gap < 0.08% ở 2D, vượt trội RRT\* rõ rệt khi lên 3D–4D về cả chi phí, độ trơn và bộ nhớ; profiling khẳng định `kd-tree` là điểm nghẽn chủ đạo khi $d$ tăng.
  - Các hạn chế hiện tại:
    - Môi trường lõi chỉ xét vật cản AABB và không gian Euclid không ràng buộc động học (*kinodynamic constraints*).
    - Tối ưu thuần độ dài làm `clearance` nhỏ (đường đi sát góc vật cản); chưa cài *tree pruning*.
    - Profiling sử dụng `cpu-clock` trên WSL2 và chỉ chạy trên 1 seed dài/lớp.
    - Hạn chế của phần mở rộng (phụ thuộc tập lệnh AVX2/BMI2, số lượng instance con).
  - Hướng phát triển tương lai: tích hợp *clearance-aware cost*, *tree pruning*, mở rộng sang BIT\* hoặc kết hợp kiểm tra va chạm SIMD.

---

### Phần 8 — References *(Tài liệu tham khảo)*
- **Phụ trách**: **Khiêm** tạo file `report/references.bib` chuẩn ban đầu; các thành viên bổ sung nếu trích dẫn thêm.
- **Chuẩn định dạng**: BibTeX (`IEEEtran` hoặc `plainnat` đánh số `[1], [2], ...`), trích dẫn đầy đủ tối thiểu 14 tài liệu chuẩn:
  - `reif1979complexity`, `hopcroft1984complexity`, `bentley1975kdtree`, `lavalle1998rrt`, `kuffner2000rrtconnect`, `karaman2011sampling`, `gammell2014informed`, `gammell2015bitstar`, `sucan2012ompl`, `strub2022aitstar`, `chamzas2022motionbenchmaker`, `thomason2024vamp`, `wilson2025fcitstar`, `mann1947test`, `clopper1934ci`.

---

### Phần 9 — Appendix *(Phụ lục — Bắt buộc theo SRS §6.2)*
- **Phụ trách**: **Khiêm** dựng khung (`sections/khiem.tex`, part `appendix`); cả 5 thành viên điền và xác nhận
- **Nội dung bắt buộc**:
  - **Phụ lục A — Bảng phân công công việc & Tỷ lệ % đóng góp**:
    - Bảng phân công chi tiết cho cả 3 hạng mục: **Mã nguồn** (AS01–AS20), **Báo cáo** (AS17, AS21–AS25), **Video & Slide** (AS18, AS21–AS25).
    - Bảng tỷ lệ % đóng góp cá nhân kèm cột xác nhận của đủ 5 thành viên (Khiêm, Vương, Long, Bảo, Hoàng), đối chiếu với lịch sử commit Git.
  - **Phụ lục B — Khai báo sử dụng công cụ AI & Minh bạch học thuật**:
    - Bảng khai báo rõ công cụ AI đã dùng (tên công cụ/mô hình), phạm vi sử dụng (hỗ trợ debug, viết unit test, kiểm tra ngữ pháp/định dạng LaTeX, v.v.), và cách nhóm kiểm chứng lại tính đúng đắn; khẳng định phân tách phần tự viết vs mã nguồn hạ tầng (`OMPL`, `VAMP`, `Eigen3`).
  - **Phụ lục C — Hướng dẫn tái lập & Liên kết bảng/đồ thị đầy đủ trên repository**:
    - Tóm tắt lệnh tái lập 1 bước (`scripts/reproduce_all.sh`), liên kết commit/tag repo & GitHub Release dữ liệu (`SHA256SUMS`).
    - Bảng chỉ mục kèm đường dẫn trực tiếp tới các file dữ liệu và bảng đầy đủ trên GitHub repository (`results/tables/as11_summary.csv`, `as11_mann_whitney.csv`, `as11_optimality_gap.csv`, `as14_tuning.csv`, `results/figures/` 34 PDF, `results/profiling/`) để người đọc tự tra cứu chi tiết mà không làm phình dung lượng báo cáo PDF.

---

## 3. Bảng ký hiệu chung (Common Notation Table)

Cả 5 thành viên sử dụng thống nhất các ký hiệu sau (sẽ được đóng gói thành macro sẵn trong `report/macros.tex`):

| Ký hiệu | Macro LaTeX đề xuất | Ý nghĩa |
| :--- | :--- | :--- |
| $d$ | `d` | Số chiều của không gian cấu hình ($d \in \{2, 3, 4\}$ ở Phần I; $d = 7$ ở Panda Phần II) |
| $X \subseteq \mathbb{R}^d$ | `\Xspace` | Không gian trạng thái (hộp $[0, 100]^d$ trong Phần I) |
| $X_{\text{obs}}, X_{\text{free}}$ | `\Xobs`, `\Xfree` | Tập vật cản và không gian tự do ($X_{\text{free}} = X \setminus X_{\text{obs}}$) |
| $x_{\text{start}}, x_{\text{goal}}, X_{\text{goal}}$ | `\xstart`, `\xgoal`, `\Xgoal` | Trạng thái xuất phát, trạng thái đích, tập đích |
| $\sigma, \Sigma_{\text{free}}$ | `\sigma`, `\Sigmafree` | Quỹ đạo liên tục hợp lệ và tập mọi quỹ đạo hợp lệ từ $x_{\text{start}}$ đến $X_{\text{goal}}$ |
| $c(\sigma), c^*$ | `c(\sigma)`, `\cstar` | Chi phí (độ dài Euclid) của quỹ đạo $\sigma$ và chi phí tối ưu toàn cục |
| $c_{\text{min}}$ | `\cmin` | Chi phí tối thiểu lý thuyết (khoảng cách Euclid $\|x_{\text{goal}} - x_{\text{start}}\|_2$) |
| $c_{\text{best}}$ | `\cbest` | Chi phí lời giải hợp lệ tốt nhất tìm được tại thời điểm hiện tại ($\infty$ nếu chưa có) |
| $T = (V, E), n = \|V\|$ | `T=(V,E)`, `n` | Cây tìm đường với tập đỉnh $V$, tập cạnh $E$ và số nút hiện tại $n$ |
| $g(v)$ | `g(v)` | Chi phí tích lũy (*cost-to-come*) từ $x_{\text{start}}$ tới đỉnh $v$ trên cây $T$ |
| $\eta$ | `\eta` | Bước mở rộng tối đa (*step size* / `range`, chốt $\eta = 2.0$) |
| $r_n$ | `\rn` | Bán kính tìm láng giềng `Near`: $r_n = \min\{\gamma (\log n / n)^{1/d}, \eta\}$ |
| $\gamma^*, \gamma, \alpha_\gamma$ | `\gammastar`, `\gamma`, `\gammafac` | Hằng số ngưỡng RRT\* (Theorem 38), hệ số bán kính $\gamma = \alpha_\gamma \gamma^*$ (chốt $\alpha_\gamma = 1.1$) |
| $\zeta_d, \lambda(\cdot)$ | `\zetad`, `\lebesgue{\cdot}` | Thể tích quả cầu đơn vị $d$-chiều $\zeta_d = \pi^{d/2}/\Gamma(d/2+1)$ và độ đo Lebesgue |
| $p_{\text{goal}}$ | `\pgoal` | Xác suất lấy mẫu trực tiếp vào đích (*goal bias*, chốt $p_{\text{goal}} = 0.2$) |
| $\hat{f}(x), X_{\hat{f}}$ | `\fhat(x)`, `\Xinf` | Hàm ước lượng chấp nhận được $\|x - x_{\text{start}}\|_2 + \|x_{\text{goal}} - x\|_2$ và tập Informed $\{x \in X : \hat{f}(x) \le c_{\text{best}}\}$ |
| $a, b$ | `a`, `b` | Bán trục lớn $a = c_{\text{best}}/2$ và bán trục nhỏ $b = \sqrt{c_{\text{best}}^2 - c_{\text{min}}^2}/2$ của hyperellipsoid |
| $x_{\text{center}}, C, L, x_{\text{ball}}$ | `\xcenter`, `C`, `L`, `\xball` | Tâm elip, ma trận xoay $C \in SO(d)$, ma trận tỉ lệ $L$, mẫu đều trong quả cầu đơn vị |
| $P(d)$ | `P(d)` | Xác suất lấy mẫu đều rơi vào tập informed: $\lambda(X_{\hat{f}}) / \lambda(X)$ |
| $\text{Gap}$ | `\optgap` | Khoảng cách tối ưu (*optimality gap*): $(c_{\text{alg}} - c^*) / c^*$ |
| $\text{Clearance}, \text{Smoothness}$ | `\clearance`, `\smoothness` | Khoảng cách an toàn tối thiểu tới vật cản và tổng bình phương góc ngoặt $\sum \theta_i^2$ |
| $N_{\text{cc}}, N_{\text{nodes}}, M_{\text{peak}}$ | `\Ncc`, `\Nnodes`, `\Mpeak` | Số lần kiểm tra va chạm (`collision_checks`), số nút mở rộng, bộ nhớ đỉnh (`peak_memory_kb`) |
| $t_{\text{first}}, \text{IQR}, \text{CI}_{95\%}$ | `\tfirst`, `\IQR`, `\CI` | Thời gian tìm lời giải đầu tiên, khoảng tứ phân vị ($Q_{75} - Q_{25}$), khoảng tin cậy 95% |
| $U, p$ | `U`, `p` | Thống kê kiểm định Mann–Whitney U và giá trị $p$-value hai phía |
| $t_{\text{cc}}, t_{\text{total}}, f_{\text{cc}}$ | `\tcc`, `\ttotal`, `\ccfrac` | Thời gian collision checking, tổng thời gian lập kế hoạch, và tỷ trọng `cc_fraction` $= t_{\text{cc}}/t_{\text{total}}$ (Phần II) |

**Quy ước đặt tên thuật toán trong văn bản & bảng**:
- Viết hoa chuẩn khi nêu tên thuật toán: **RRT\***, **Informed RRT\***, **OMPL RRT-Connect**, **FCIT\***, **AORRTC**, **VAMP RRT-Connect**.
- Khi trích tên định danh CSV/CLI: dùng kiểu chữ monospace (`rrt_star`, `informed_rrt_star`, `ompl_rrtconnect`, `vamp_fcit`, `vamp_aorrtc`, `vamp_rrtc`).

---

## 4. Kiến trúc thư mục `report/` & Quy ước ghép file dự kiến

Khi dàn ý này được duyệt, khung LaTeX sẽ được tạo theo cấu trúc sau:

```text
report/
├── OUTLINE.md              # Tài liệu dàn ý & bảng ký hiệu (file này)
├── README.md               # Hướng dẫn biên dịch PDF & quy ước viết cho 5 thành viên
├── Makefile                # Lệnh `make pdf` / `make clean` (hỗ trợ latexmk/pdflatex)
├── main.tex                # File chủ ghép đúng 9 phần theo SRS §6.2
├── preamble.tex            # Gói LaTeX, font tiếng Việt, định dạng trang, định nghĩa \inputpart / \ifpart
├── macros.tex              # Toàn bộ macro ký hiệu chung từ Mục 3
├── references.bib          # Cơ sở dữ liệu BibTeX chuẩn (≥ 14 tài liệu gốc)
├── figures/                # Chứa ảnh copy từ results/raw/as12/ (PNG) nếu cần; các PDF trong results/figures/ dùng trực tiếp qua \graphicspath{{../results/figures/}{figures/}}
├── tables/                 # Các bảng tóm tắt chọn lọc hoặc wrapper cho bảng trong ../results/tables/
└── sections/
    ├── khiem.tex           # Parts: intro, problem, algo_ds, analysis_complexity, analysis_profiling, ext_core_improvements, conclusion, appendix
    ├── vuong.tex           # Parts: algo_sampling, analysis_informed
    ├── long.tex            # Parts: algo_rrtstar, analysis_correctness
    ├── bao.tex             # Parts: exp_setup, exp_ablation, ext_setup
    └── hoang.tex           # Parts: exp_results, exp_stats_gap, ext_results
```

### Quy ước kỹ thuật để tránh xung đột khi 5 người viết song song
1. **Mỗi người chỉ chỉnh sửa `report/sections/<tên>.tex` của mình** (và chỉ thêm entry vào `references.bib` nếu có nguồn mới).
2. **Cách khai báo mảnh nội dung trong `sections/<tên>.tex`**:
   ```latex
   \ifpart{algo_sampling}
   \subsection{Bộ kiểm tra va chạm và lấy mẫu Informed}
   \label{sec:algo_sampling}
   % Viết nội dung, công thức, \begin{algorithm}, \begin{figure}, \begin{table} bình thường...
   \fi
   ```
   Trong `main.tex`, khung sẽ gọi đúng thứ tự 9 chương, ví dụ:
   ```latex
   \section{Algorithms}
   \inputpart{sections/khiem}{algo_ds}
   \inputpart{sections/vuong}{algo_sampling}
   \inputpart{sections/long}{algo_rrtstar}
   ```
   *(Lưu ý: không viết các lệnh TeX nguyên thuỷ `\if...` chưa đóng trong nội dung; các lệnh thuật toán viết hoa `\If{...}\EndIf` của `algpseudocode` hoạt động hoàn toàn bình thường.)*
3. **Quy ước đặt nhãn (`\label`)**: dùng tiền tố thống nhất `sec:`, `fig:`, `tab:`, `alg:`, `eq:`, `thm:` (ví dụ `\label{thm:informed_set}`, `\label{tab:optimality_gap}`).
4. **Đường dẫn hình ảnh**: `preamble.tex` khai báo `\graphicspath{{../results/figures/}{figures/}}` nên khi chèn đồ thị AS11 chỉ cần viết `\includegraphics[width=\linewidth]{runtime_loglog.pdf}` mà không phải copy trùng 34 file PDF vào `report/`.

---

## 5. Mốc phối hợp sau khi chốt AS17

| Mốc | Việc cần làm | Phụ trách |
| :---: | :--- | :--- |
| **09–10/12** | Duyệt dàn ý `report/OUTLINE.md` $\to$ dựng khung LaTeX `report/`, biên dịch kiểm chứng ra PDF, mở PR AS17 vào `phase2-extension` | Khiêm |
| **09–10/12** | Đồng bộ mẫu slide & kịch bản video (AS18) với đúng 5 chủ đề & dàn ý đã chốt | Vương |
| **13/12** | Chốt trạng thái Phần 6 (GO/NO-GO & dữ liệu Panda nếu GO); chốt người ghép báo cáo, điều phối quay, dựng video, nộp LMS | Khiêm điều phối; Bảo & Hoàng chốt Phần II |
| **14–18/12** | 5 thành viên điền nội dung vào `report/sections/<tên>.tex` (AS21–AS25); ghép bản nháp đủ 9 phần ngày **18/12** | Cả nhóm |
| **19/12** | Quay video chung (≥ 4 phút/người, có tên trên màn hình, có animation AS12) | Cả nhóm |
| **22/12** | Hoàn tất chỉnh sửa báo cáo PDF cuối, điền đủ Phụ lục % đóng góp & khai báo AI, tag repo | Cả nhóm; Khiêm tag repo |
