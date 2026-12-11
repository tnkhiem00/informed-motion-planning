# Kịch bản video & sườn slide (AS18)

* **Video**: 20–25 phút, mỗi người tự trình bày phần mình **≥ 4 phút**, **tên người trình bày hiện trên màn hình**, bắt buộc có **demo animation** và kết quả thực nghiệm (SRS 6.2; rubric *Video thuyết trình* 25%).
* **Mốc**: slide đầy đủ 18/12 · quay chung 19/12 · video dựng xong 22/12 (kế hoạch tổng thể mục 6).
* **Bám dàn ý báo cáo AS17** ([`report/OUTLINE.md`](../../report/OUTLINE.md)): mỗi phần video trình bày đúng các mục báo cáo của người đó, cùng thứ tự, cùng hình/bảng. Ký hiệu dùng theo bảng ký hiệu chung (OUTLINE §3, `report/macros.tex`).
* Số liệu trích trong file này lấy từ `results/tables/` và OUTLINE; người trình bày kiểm tra lại với bảng đã chốt trước khi đưa lên slide.

## 1. Thứ tự và thời lượng

| # | Phần | Người | Mục báo cáo | Mục tiêu | Cho phép | Số slide |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: |
| 0 | Mở đầu | Khiêm | §1 | 0:30 | 0:20–0:40 | 2 |
| 1 | Bài toán, cấu trúc dữ liệu & độ phức tạp | Khiêm | §2, §3.1, §4.1, §4.2 | 4:25 | 4:05–4:40 | 7 |
| 2 | RRT\* & Informed RRT\* | Long | §3.3, §4.4 | 4:25 | 4:05–4:40 | 8 |
| 3 | Kiểm tra va chạm & Informed sampling | Vương | §3.2, §4.3 | 4:25 | 4:05–4:40 | 7 |
| 4 | Thiết kế thực nghiệm, baseline & ablation (Phần I) | Bảo | §5.1, §5.2 | 3:35 | 3:20–3:45 | 6 |
| 5 | Kết quả, thống kê, optimality gap & đối chiếu paper gốc (Phần I) | Hoàng | §5.3, §5.4 | 3:35 | 3:20–3:45 | 8 |
| 6 | Phần mở rộng: FCIT\* trên Panda 7-DoF (VAMP) · 6a Bảo 0:50, 6b Hoàng 0:55 | Bảo + Hoàng | §6.1, §6.2 | 1:45 | 1:30–1:50 | 5 |
| 7 | Kết luận, hạn chế & cải tiến | Khiêm | §6.3, §7 | 1:00 | 0:45–1:00 | 4 |
| | **Tổng** | | | **23:40** | **21:30–25:00** | **47** |

* **Mỗi người ≥ 4:25**: Khiêm 4:25 (chưa tính mở đầu, kết luận), Long 4:25, Vương 4:25, Bảo 3:35 + 0:50 = 4:25, Hoàng 3:35 + 0:55 = 4:30. Sàn của rubric là 4:00; mục tiêu 4:25 chừa 25 giây cho việc nói nhanh hơn khi quay thật.
* **Thứ tự Khiêm → Long → Vương**: Long trình bày khung vòng lặp RRT\*, Rewire, 4 bất biến và PC vs AO trước, rồi chốt bằng bước `Sample(c_best)`; Vương nối tiếp bằng câu hỏi *lấy mẫu ở đâu*. Nhờ vậy không nhắc `changeParent`, Rewire, AO hay chiếu demo rewire trước khi chúng được giải thích.
* **Phần mở rộng tách riêng ở Phần 6**, ngay sau kết quả Phần I, khớp thứ tự báo cáo (§5 Core → §6 Extension). Bảo và Hoàng mỗi người quay 2 clip (Phần I và Phần mở rộng).
* **Mỗi phần mở bằng slide chuyển phần** (số phần, tên phần, một câu mô tả, người trình bày; khoảng 5 giây), tính trong thời lượng của phần đó.
* Nhịp khoảng 40 giây/slide. Phần nào vượt mức *Cho phép* thì cắt slide, không nói nhanh hơn.

## 2. Quy ước slide chung

File mẫu: [`slide-template.pptx`](slide-template.pptx), 23 slide xếp theo thứ tự video: mở đầu, rồi mỗi phần gồm slide chuyển phần và các slide mẫu của người đó (Phần 6 hiện chỉ có slide chuyển phần, chờ số liệu AS16/AS20), cuối cùng là kết luận, hạn chế & cải tiến, tài liệu tham khảo và phụ lục mã nguồn (khớp §7, §8, §9 của báo cáo). Phong cách: nền trắng, tông xanh dương và xanh navy, tiêu đề in hoa, thẻ bo góc, chân trang navy. Mỗi slide mẫu có ghi chú (speaker notes) hướng dẫn cách dùng; muốn thêm slide thì nhân bản slide mẫu cùng loại (chuột phải → Duplicate Slide) rồi thay nội dung.

* **Khổ 16:9.** Mỗi slide chỉ một ý; chữ thân bài ≥ 18 pt; công thức ít, chỉ giữ dòng cần thiết.
* **Tên người trình bày**: ở chân trang navy của mọi slide trong phần đó, ví dụ `Vương · Va chạm & informed sampling`. Ở Phần 6, slide của Bảo ghi `Bảo · Phần mở rộng`, slide của Hoàng ghi `Hoàng · Phần mở rộng`. Đây là cách chắc chắn nhất để thoả yêu cầu *hiển thị tên*, kể cả khi chỉ quay màn hình. Khi dựng, thêm lower-third lúc đổi người.
* **Nhãn phần đang nói**: nhãn xanh bo tròn ở góc trên bên trái mọi slide nội dung, ví dụ `PHẦN 03 · KIỂM TRA VA CHẠM & INFORMED SAMPLING`, để người xem biết đang ở phần nào. Nhãn này là ô "part" của layout, nên slide nhân bản hay slide mới tạo từ layout đều có sẵn; chỉ cần gõ đúng tên phần. Tiêu đề tự hiện in hoa, gõ chữ thường như bình thường.
* **Ký hiệu** theo OUTLINE §3: `X`, `X_obs`, `X_free`, `x_start`, `x_goal`, `c*`, `c_min`, `c_best`, `g(v)`, `η`, `r_n`, `γ = α_γ·γ*`, `p_goal`, `X_f̂`, `P(d)`, `Gap`, `N_cc`, `t_first`. Tên thuật toán viết **RRT\***, **Informed RRT\***, **OMPL RRT-Connect**, **FCIT\***; tên trong CSV/CLI viết monospace (`informed_rrt_star`).
* **Các loại trang mẫu cần có**: tiêu đề (môn học, giảng viên, bảng họ tên + MSHV) · mục lục 6 phần kèm tên người · chuyển phần (số phần, tên phần, người trình bày) · lý thuyết (định nghĩa / định lý / chứng minh gọn) · hình vẽ bằng shape (slab test) · mã giả · hình kết quả (1 hình + 1 câu kết luận) · bảng · demo video · kết luận · hạn chế & cải tiến · tài liệu tham khảo · phụ lục mã nguồn.
* **Hình/bảng dùng lại của báo cáo**: cùng tên nhãn với OUTLINE (ví dụ `tab:dim_probability`, `fig:ablation`) để người xem video và người đọc báo cáo thấy cùng một kết quả.
* **Trích dẫn** ở chân slide dạng `[Gammell 2014]`, `[Karaman & Frazzoli 2011]`; danh sách đầy đủ ở slide tài liệu tham khảo, khớp `report/references.bib` (năm theo hội nghị/tạp chí: BIT\* 2015, AIT\*/EIT\* 2022, VAMP 2024, FCIT\* 2025).
* **Màu thống nhất với animation AS12**: cây `#4c78a8` (xanh), rewire `#f58518` (cam), đường tốt nhất `#e45756` (đỏ), elip informed `#9467bd` (tím), vật cản `#6b6b6b` (xám). Màu planner giữ như đồ thị AS11.
* **Hình**: `results/figures/*.pdf` cần xuất sang PNG 300 dpi (hoặc SVG) để chèn vào PowerPoint.

## 3. Kịch bản từng phần

Mỗi phần gồm: sườn slide (thời lượng), demo/kết quả minh hoạ và câu chuyển sang phần sau. Lời dẫn chỉ ghi ý chính; mỗi người tự viết lời nói của mình.

### Phần 0 — Mở đầu (Khiêm, 0:30 · §1)

| Slide | Nội dung | Thời lượng |
| :---: | :--- | :---: |
| 0.1 | Tên đề tài *Informed & Batch Sampling-based Planning*, môn học, giảng viên, 5 thành viên kèm MSHV. | 0:10 |
| 0.2 | Mục lục 6 phần kèm tên người trình bày. Một câu nêu câu hỏi của đề tài: *biết một lời giải rồi thì nên lấy mẫu ở đâu để cải thiện nhanh nhất?* | 0:20 |

### Phần 1 — Bài toán, cấu trúc dữ liệu & độ phức tạp (Khiêm, 4:25 · §2, §3.1, §4.1, §4.2)

| Slide | Nội dung | Thời lượng |
| :---: | :--- | :---: |
| 1.0 | **Chuyển phần**: `01 · Bài toán, cấu trúc dữ liệu & độ phức tạp`, Khiêm. | 0:05 |
| 1.1 | **Định nghĩa hình thức** (5.2.1): `X ⊆ ℝ^d`, `X_obs`, `X_free`, `x_start`, `x_goal`, quỹ đạo `σ`, chi phí `c(σ)` = độ dài, mục tiêu `c*`. Hình: scene `c1_a`. | 0:45 |
| 1.2 | **Độ khó PSPACE-hard** [Reif 1979; Hopcroft et al. 1984] → vì sao dùng sampling. Tổng quan: RRT → RRT\* → Informed RRT\* → BIT\* / AIT\* / EIT\* / FCIT\*. | 0:45 |
| 1.3 | **Cấu trúc dữ liệu** (§3.1). Mở bằng một câu giới thiệu nhanh RRT\*: mỗi vòng lặp tìm nút gần nhất, tìm các nút lân cận và chèn nút mới, nên cần hai cấu trúc sau. `KdTree` trên mảng phẳng, trục chia `depth % d`, `nearest`/`near` có cắt tỉa, rebuild định kỳ; `Tree` lưu `g(v)`, `changeParent` lan truyền `Δg` xuống cây con. | 0:55 |
| 1.4 | **Bán kính `r_n`** (5.1.3): `r_n = min{γ (log n / n)^{1/d}, η}` → `E[|X_near|] = O(log n)`. | 0:40 |
| 1.5 | **Độ phức tạp mỗi vòng lặp** (5.2.3, `tab:complexity`): trung bình vs xấu nhất (kd-tree có hệ số `2^d`, `changeParent` xấu nhất `O(n)`); bộ nhớ `O(n·d)`. | 0:30 |
| 1.6 | **Kiểm chứng** (5.2.4, `fig:runtime_loglog`, `tab:profiling_summary`): `KdTree` chiếm 36.8% (C1) → 38.6% (C2) → 72.7% (C3 4D); `nearestRec` tăng từ 3.2% lên 45.0% ở 4D. | 0:45 |

* **Kết quả minh hoạ**: `results/figures/runtime_loglog.pdf`; bảng profiling ở `docs/acceptance-phase1.md` §3.1.
* **Chuyển**: “Long sẽ trình bày vòng lặp RRT\* chạy trên hai cấu trúc này.”

### Phần 2 — RRT\* & Informed RRT\* (Long, 4:25 · §3.3, §4.4)

| Slide | Nội dung | Thời lượng |
| :---: | :--- | :---: |
| 2.0 | **Chuyển phần**: `02 · RRT* & Informed RRT*`, Long. | 0:05 |
| 2.1 | **Mã giả thống nhất** (`alg:informed_rrt_star`): Sample → Nearest → Steer(`η`) → isMotionValid → Near(`r_n`) → ChooseParent → Insert → Rewire → cập nhật `c_best`. | 0:50 |
| 2.2 | **ChooseParent & Rewire bằng hình**: demo 5–8 giây đầu video `c1_a`, chỉ vào cạnh cam (rewire). | 0:40 |
| 2.3 | **Lựa chọn thiết kế**: `γ = α_γ·γ*`, nối đích không chèn `x_goal` vào kd-tree, cùng một lớp có cờ `informed` và `rewire` (phục vụ ablation), không prune cây. | 0:40 |
| 2.4 | **Tinh chỉnh AS14** trên `scenes/tune/` (`tab:as14_tuning`): chốt `η = 2.0`, `α_γ = 1.1`, `p_goal = 0.2`; `p_goal = 0` làm 4D chỉ giải được 0/3, `0.2` giải được 3/3. | 0:35 |
| 2.5 | **Tính đúng** (5.2.2): 4 bất biến (đỉnh/cạnh trong `X_free`, cây không chu trình, `g(v)` nhất quán, `c_best` không tăng); điều kiện dừng theo ngân sách. | 0:40 |
| 2.6 | **PC vs AO** (5.1.4, `tab:pc_vs_ao`): hai công thức cạnh nhau; RRT / RRT-Connect chỉ PC, RRT\* / Informed RRT\* đạt AO nhờ Rewire và `r_n`. | 0:45 |
| 2.7 | **Chốt bằng `Sample(c_best)`**: tô màu dòng Sample trong mã giả, chỗ duy nhất hai planner khác nhau. RRT\* lấy mẫu đều trên `X`; Informed RRT\* lấy mẫu trong một vùng nhỏ hơn khi đã có `c_best`. | 0:10 |

* **Demo**: đoạn đầu `c1_a_informed_seed7.mp4`. Đề xuất bổ sung video RRT\* cùng scene, cùng seed để đặt cạnh nhau (xem mục 4).
* **Chuyển**: “Vùng nhỏ hơn đó là gì, và lấy mẫu trong đó thế nào, Vương sẽ trình bày.”

### Phần 3 — Kiểm tra va chạm & Informed sampling (Vương, 4:25 · §3.2, §4.3)

| Slide | Nội dung | Thời lượng |
| :---: | :--- | :---: |
| 3.0 | **Chuyển phần**: `03 · Kiểm tra va chạm & Informed sampling`, Vương. | 0:05 |
| 3.1 | **Kiểm tra va chạm chính xác** (FR-2): mọi `isValid`/`isMotionValid` trong vòng lặp của Long đều qua bộ kiểm tra này. Slab test trên hộp AABB, không rời rạc hoá; bộ đếm `N_cc` tách khỏi phép tính `clearance`. Đặt đầu phần để phần còn lại đi liền mạch elip → chứng minh → lấy mẫu → `P(d)` → demo. | 0:40 |
| 3.2 | **Ý tưởng & định nghĩa**: `f̂(x) = ‖x − x_start‖ + ‖x_goal − x‖`, tập informed `X_f̂ = {x ∈ X : f̂(x) ≤ c_best}`: elip có tiêu điểm start/goal, `a = c_best/2`, `b = √(c_best² − c_min²)/2`. | 0:40 |
| 3.3 | **Định lý bao phủ** (5.1.1, `thm:informed_set`): bất đẳng thức tam giác trên `σ₁` và `σ₂` → mọi điểm trên đường có `c(σ) < c_best` đều thuộc `X_f̂`. Hệ quả: bỏ mẫu ngoài elip không làm mất lời giải tốt hơn, giữ asymptotic optimality mà Long vừa trình bày. | 0:45 |
| 3.4 | **Lấy mẫu trực tiếp** (`alg:hyperellipsoid`) [Gammell 2014, Thuật toán 2]: `x_rand = C·L·x_ball + x_center`, `C ∈ SO(d)` từ SVD, `x_ball` = vector Gaussian chuẩn hoá × `u^{1/d}`. Goal bias `p_goal` áp ở mọi vòng lặp. Lấy mẫu trong vùng nhỏ hơn (elip hoặc `X`) rồi loại theo vùng kia. Không sinh NaN khi `c_best ≈ c_min`. | 0:45 |
| 3.5 | **Hiệu ứng số chiều** (5.1.2, `tab:dim_probability`): công thức `λ(X_f̂)`, `P(d) = λ(X_f̂)/λ(X)` với `X = [0,100]^d`, `c_min = 70`, `d = 2, 3, 4, 7`. | 0:45 |
| 3.6 | **Demo tổng hợp** (`fig:as12_demo`): phát trọn video `c2_w06` (~22 giây); cây mở rộng, cạnh rewire và elip co lại khi `c_best` ở chân video giảm và tiến về `c_min`. | 0:45 |

* **Demo**: `c2_w06_informed_seed7.mp4` (chính), `c1_a_informed_seed7.mp4` (dự phòng).
* **Chuyển**: “Bảo trình bày cách nhóm đo các planner này.”

### Phần 4 — Thiết kế thực nghiệm, baseline & ablation (Bảo, 3:35 · §5.1, §5.2)

| Slide | Nội dung | Thời lượng |
| :---: | :--- | :---: |
| 4.0 | **Chuyển phần**: `04 · Thiết kế thực nghiệm, baseline & ablation (Phần I)`, Bảo. | 0:05 |
| 4.1 | **Ba lớp bài toán** (`tab:benchmark_scenes`): C1 nhiều vật cản (45 / 60 / 75 hộp), C2 khe hẹp (`w = 12 / 6 / 2`), C3 2D–4D (16 hộp, `c_min = 70`). Tập `tune/` tách khỏi `test/`. | 0:45 |
| 4.2 | **Baseline OMPL RRT-Connect & công bằng**: chung `CollisionChecker` và bộ đếm, `range = η = 2.0`, tắt simplification, cùng ngân sách 2 s (2D) / 5 s (3–4D), 1 process/run; 50 seed → 2.150 run. | 0:45 |
| 4.3 | **Môi trường & tái lập** (`tab:hardware_env`): `reproduce_all.sh --full` trên clone sạch (1 giờ 20 phút), `verify_phase1.py --strict` 5/5 PASS, checksum dữ liệu. | 0:40 |
| 4.4 | **Ablation OFAT** trên `c1_b` (5.2.5): reference so với 6 biến thể `α_γ ∈ {0.5, 2, 4}`, `p_goal ∈ {0, 0.05}`, tắt rewire; mỗi lần đổi một tham số để tách riêng tác động. | 0:30 |
| 4.5 | **Kết quả ablation** (`fig:ablation`): tắt rewire làm chi phí tăng (70.930 so với 70.833, p ≈ 7·10⁻¹⁸) và độ trơn kém khoảng 8 lần; `α_γ = 0.5` kém hơn reference (p ≈ 9·10⁻¹¹); `p_goal = 0` làm lời giải đầu chậm khoảng 5.4 lần nhưng chi phí cuối không đổi (p ≈ 0.09). | 0:50 |

* **Kết quả minh hoạ**: hình 3 lớp scene (cần tạo, xem mục 4), `results/figures/c1_b_ablation.pdf`.
* **Chuyển**: “Với thiết kế đó, Hoàng trình bày kết quả Phần I.”

### Phần 5 — Kết quả, thống kê, optimality gap & đối chiếu paper gốc (Hoàng, 3:35 · §5.3, §5.4)

| Slide | Nội dung | Thời lượng |
| :---: | :--- | :---: |
| 5.0 | **Chuyển phần**: `05 · Kết quả, thống kê & đối chiếu paper gốc (Phần I)`, Hoàng. | 0:05 |
| 5.1 | **Tỉ lệ thành công & lời giải đầu**: 100% trên cả 12 scene (CI 95% `[0.929, 1]`); `t_first` của Informed RRT\* và RRT\* khác nhau không có ý nghĩa, vì elip chỉ có tác dụng sau lời giải đầu. | 0:30 |
| 5.2 | **Chi phí theo thời gian C1, C2** (`fig:c1_c2_curves`): `c1_b_cost_time`, `c2_w02_cost_time`. | 0:35 |
| 5.3 | **Hiệu ứng số chiều ở C3** (`fig:c3_dim_curves`): 3D chi phí 76.33 so với 81.22, độ trơn 1.64 so với 11.55; 4D chi phí chênh lệch không có ý nghĩa (p ≈ 0.6) nhưng bộ nhớ giảm khoảng 40%. Nối lại với `P(d)` ở phần 3. | 0:40 |
| 5.4 | **Chất lượng & tài nguyên** (`tab:quality_metrics`): đánh đổi clearance và độ dài; OMPL dừng ngay khi có lời giải nên chỉ tốn khoảng 9 MB; Informed RRT\* dùng ít RAM hơn RRT\* 39–73%. | 0:25 |
| 5.5 | **Mann–Whitney U** (`tab:mann_whitney_main`): chi phí Informed RRT\* thấp hơn RRT\* với p ≈ 7·10⁻¹⁸ ở mọi scene 2D/3D; 4D không có ý nghĩa. | 0:25 |
| 5.6 | **Optimality gap** trên 8 scene 2D (`tab:optimality_gap`, `fig:gap_curves`): Informed RRT\* 0.008–0.081%, RRT\* 0.086–0.243%, OMPL 19.8–33.4%. | 0:30 |
| 5.7 | **Đối chiếu paper gốc** [Karaman & Frazzoli 2011; Gammell 2014]: kết quả Phần I khớp ở đâu, khác ở đâu. | 0:25 |

* **Kết quả minh hoạ**: `c1_b_cost_time.pdf`, `c2_w02_cost_time.pdf`, `c3_{2d,3d,4d}_a_cost_time.pdf`, `c1_b_gap.pdf`, `c2_w02_gap.pdf`, `c3_2d_a_gap.pdf`; bảng `as11_mann_whitney`, `as11_optimality_gap`.
* **Chuyển**: “Phần I dùng hộp AABB nên kiểm tra va chạm rất rẻ. Phần mở rộng xem điều gì thay đổi trên một robot thật.”

### Phần 6 — Phần mở rộng: FCIT\* trên Panda 7-DoF (Bảo + Hoàng, 1:45 · §6.1, §6.2)

Số liệu và biểu đồ điền sau khi AS16/AS20 hoàn tất.

| Slide | Người | Nội dung | Thời lượng |
| :---: | :---: | :--- | :---: |
| 6.0 | Bảo | **Chuyển phần**: `06 · Phần mở rộng: FCIT* trên Panda 7-DoF (VAMP)`, Bảo & Hoàng. | 0:05 |
| 6.1 | Bảo | **Cầu nối**: profiling Phần I cho thấy kiểm tra va chạm chỉ chiếm < 2% thời gian ở AABB. Chuyển sang VAMP v0.6.4 (ghim commit), Panda 7-DoF, 15 bài MotionBenchMaker; planner FCIT\* / AORRTC / RRTC. | 0:20 |
| 6.2 | Bảo | **Phần tự viết & cách đo**: ranh giới giữa mã VAMP và phần nhóm viết (patch profiler `VAMP_CC_PROFILE`); đo overhead bằng cách chạy ON/OFF cùng seed. | 0:25 |
| 6.3 | Hoàng | **Bảng kết quả kiểu Table I** của paper FCIT\*: tỉ lệ giải, thời gian, chi phí theo planner; kiểm định Mann–Whitney. | 0:30 |
| 6.4 | Hoàng | **Biểu đồ `cc_fraction` kèm số đo overhead** (FR-8.2) và đối chiếu paper FCIT\* [Wilson et al. 2025]. | 0:25 |

* Bảo 0:50 (6.0–6.2), Hoàng 0:55 (6.3–6.4).
* **Chuyển**: “Khiêm tổng kết.”

### Phần 7 — Kết luận, hạn chế & cải tiến (Khiêm, 1:00 · §6.3, §7)

| Slide | Nội dung | Thời lượng |
| :---: | :--- | :---: |
| 7.1 | **Kết luận** (§7), 3 thẻ: gap < 0.08% ở 2D; vượt trội rõ ở 2D/3D, ở 4D giảm khoảng 40% RAM còn chi phí chênh lệch không có ý nghĩa thống kê; kd-tree là điểm nghẽn khi `d` tăng. Thêm một câu về phần mở rộng sau khi AS16/AS20 có kết quả. | 0:25 |
| 7.2 | **Hạn chế & cải tiến** (§6.3), 2 cột, mỗi cột tối đa 3 ý: hạn chế (chỉ AABB, chưa có ràng buộc động học, chưa prune cây); cải tiến (tối ưu `changeParent`, prune cây theo `c_best`, thử BIT\*). Chi tiết khác (clearance nhỏ, profiling trên WSL2, lọc chi phí trước khi đọc đồng hồ trong Rewire) để ở báo cáo. | 0:25 |
| 7.3 | 2 slide: tài liệu tham khảo; phụ lục: link repo và 3 lệnh tái lập (Phụ lục C). | 0:10 |

## 4. Danh sách demo và hình minh hoạ

| Asset | Trạng thái | Dùng ở | Nguồn / người làm |
| :--- | :---: | :---: | :--- |
| `c1_a_informed_seed7.mp4` | có | 2, 3 | `scripts/make_demo_videos.sh` |
| `c2_w06_informed_seed7.mp4` + `.png` | có | 3 | `scripts/make_demo_videos.sh`; PNG cũng dùng cho `fig:as12_demo` |
| Video RRT\* cùng scene, cùng seed để so sánh | **cần làm** | 2 | Vương: thêm planner `rrt_star` vào `make_demo_videos.sh` |
| Bảng `P(d)` (`tab:dim_probability`) | **cần làm** | 3 | Vương (dùng chung với báo cáo §4.3) |
| Hình 3 lớp scene C1/C2/C3 | **cần làm** | 1, 4 | Bảo (vẽ từ `scenes/test/*.scene`) |
| `runtime_loglog.pdf`, bảng profiling | có | 1 | `results/figures/`, `docs/acceptance-phase1.md` §3 |
| `c1_b_ablation.pdf` | có | 4 | `results/figures/` (AS11) |
| `*_cost_time.pdf`, `*_gap.pdf` | có | 5 | `results/figures/` (AS11) |
| Bảng Mann–Whitney, optimality gap | có | 5 | `results/tables/as11_*.csv` |
| Bảng kiểu Table I (Panda) | chờ AS16/AS20 | 6 | Hoàng |
| Biểu đồ `cc_fraction` + số đo overhead ON/OFF | chờ AS16/AS20 | 6 | Bảo (đo), Hoàng (vẽ) |

Video MP4 không commit (`results/videos/` nằm trong `.gitignore`). Ai cần thì chạy lại `scripts/make_demo_videos.sh` hoặc lấy từ PR #14.

## 5. Quay và dựng

* Mỗi người quay phần mình: quay màn hình slide 1080p, mic riêng, webcam tuỳ chọn. Tên file `partN_<ten>.mp4`, ví dụ `part3_vuong.mp4`.
* Bảo và Hoàng quay 2 clip mỗi người: `part4_bao.mp4` + `part6a_bao.mp4`, `part5_hoang.mp4` + `part6b_hoang.mp4`. Cả 2 lượt đều giữ chân trang tên người trình bày và lower-third để giảng viên dễ cộng đủ ≥ 4 phút/người.
* Bấm giờ trước buổi quay 19/12. Dưới mức *Cho phép* thì bổ sung nội dung, trên mức đó thì cắt slide.
* Demo: phát MP4 trực tiếp lúc quay, hoặc để trống 1 slide demo và chèn video khi dựng.
* Khi dựng: lower-third tên người ở đầu mỗi phần và đầu mỗi clip của Phần 6, kiểm tra tổng thời lượng 20–25 phút, đăng YouTube/Drive ở chế độ **xem công khai không cần đăng nhập**.

## 6. Việc cần nhóm chốt

* [x] **Thông điệp 4D**: theo số liệu thật: vượt trội rõ ở 2D/3D; ở 4D giảm khoảng 40% RAM, chi phí chênh lệch không có ý nghĩa thống kê (`c3_4d_a/b`: 116.1 so với 117.0–117.3, p ≈ 0.6). Khiêm cập nhật OUTLINE §5.3, §7.
* [x] **Mở đầu & kết luận**: Khiêm.
* [x] **Phần mở rộng**: GO, trình bày đầy đủ ở Phần 6; điền số liệu/biểu đồ sau khi AS16/AS20 hoàn tất.
* [ ] **Người dựng video**: Khiêm chốt chậm nhất 13/12.
