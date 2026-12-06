# Kế hoạch công việc — Hoàng

* **Chủ đề trình bày**: Kết quả & thống kê — Tỉ lệ thành công, thời gian tới lời giải đầu, đường cong chi phí–thời gian, kiểm định Mann–Whitney và p-value; optimality gap so với c* (5.2.6); so sánh với kết quả trong paper.
* **Lịch tổng**: [kế hoạch tổng thể](2026-11-18-master-plan.md) · **Tiến độ**: [hướng dẫn tracking](2026-11-18-master-plan.md#tracking)
* **Tài liệu thiết kế**: [Phần I](../design/2026-11-17-part1-core-design.md) · [Phần II](../design/2026-11-17-part2-bonus-design.md) · [SRS](../../requirements/SRS.md)

> Đọc bảng tổng quan để xem lịch, mục **Cách bắt đầu** để làm ngay và từng task để kiểm tra đầu ra cần bàn giao. Bạn tự chọn cách triển khai, tuân theo interface trong tài liệu thiết kế.

## Tổng quan

| Mã | Giai đoạn | Việc | Thời gian | Phụ thuộc |
| :---: | :---: | :--- | :---: | :--- |
| AS07 | 1 | Công cụ tính c* tối ưu (2D) | 23/11 – 25/11 | AS02 |
| AS04 | 1 | Bộ bài toán 3 lớp | 25/11 – 26/11 | AS07 |
| AS11 | 1 | Thống kê & đồ thị | 04/12 – 05/12 | AS07, AS13 |
| AS20 | 2 | Mở rộng: bài toán Panda & phân tích | 12/12 – 13/12 | AS16 |
| AS25 | 3 | Báo cáo + slide + trình bày: Kết quả & thống kê | 14/12 – 22/12 | AS11, AS17, AS18, AS20 |

## Cách bắt đầu

Áp dụng [quy tắc làm độc lập](2026-11-18-master-plan.md#lam-doc-lap): dùng bản tạm/dữ liệu giả để bắt đầu và kiểm thử riêng. Task yêu cầu tích hợp chỉ hoàn thành khi chạy đạt với module/dữ liệu thật; ghi đầu vào còn thiếu vào tracking.

* **AS07, AS04**: làm AS07 trước dựa trên `CollisionChecker` (AS02), sau đó sinh bộ bài toán 3 lớp (AS04) và dùng AS07 kiểm tra mọi bài 2D đều có lời giải.
* **AS11**: viết và kiểm trên CSV giả đúng header chung; chạy lại trên CSV thật ngày 04–05/12 ngay khi AS13 bàn giao dữ liệu.
* **AS20**: chuẩn bị và bàn giao bài toán Panda `.prob` sớm ngày 09/12 cho Bảo/Long; nhận đủ dữ liệu từ AS16 ngày 12/12 và chốt phân tích 12–13/12.
* **AS25**: viết trong `report/sections/hoang.tex`; có thể viết trước khi dàn ý và mẫu slide được chốt.

## Giai đoạn 1 — Hoàn tất core & thực nghiệm (18/11 – 06/12)

### AS07 — Công cụ tính c* tối ưu (2D)

- **Tiến độ 25/11**: Đã triển khai trên nhánh `p1/hoang/AS07-optimal` và bổ sung
  kiểm thử hồi quy theo review PR cho symlink/hard link và khe hẹp hơn ε.
  Công cụ dùng `CollisionChecker` thật của AS02; 19 test AS07 (gồm CLI) và toàn bộ
  149 test đang có đều đạt trên bản Release (GCC 13). Đã thử lệnh batch trong
  README với scene trộn 2D/3D/4D, chỉ scene 2D được truyền vào công cụ.
  Cách dùng và giới hạn của phép dịch góc ε nằm trong README; chưa có bộ scene
  AS04 trên nhánh tích hợp để xuất bảng tham chiếu cho toàn bộ thí nghiệm.
- **Thời gian**: 23/11 – 25/11
- **Phụ thuộc**: AS02
- **Việc cần làm**: Tính chi phí đường đi tối ưu thật c* cho bản đồ 2D bằng đồ thị tầm nhìn + Dijkstra, dùng lại bộ kiểm tra va chạm của nhóm, để tính optimality gap.
- **Điều kiện hoàn thành**:
  - Đúng với các bài tính tay được
  - Trả `inf` khi không có đường
  - Unit test của module chạy đạt
- **Tham chiếu**: Thiết kế Phần I §I.4.8; SRS 5.2.6

### AS04 — Bộ bài toán 3 lớp

- **Thời gian**: 25/11 – 26/11
- **Phụ thuộc**: AS07
- **Việc cần làm**: Sinh bài toán cho 3 lớp (nhiều vật cản 2D, hành lang hẹp nhiều độ rộng khe, nhiều chiều 2–4D) với seed cố định, tách tập tinh chỉnh và tập đánh giá, lưu vào repo.
- **Điều kiện hoàn thành**:
  - Chạy lại cho kết quả y hệt
  - Mọi bài 2D có lời giải (kiểm bằng công cụ c* của AS07)
- **Tham chiếu**: Thiết kế Phần I §I.6; SRS FR-6

### AS11 — Thống kê & đồ thị

- **Thời gian**: 04/12 – 05/12
- **Phụ thuộc**: AS07, AS13
- **Việc cần làm**:
  - Đọc CSV và tính tỉ lệ thành công/khoảng tin cậy, thời gian tới lời giải đầu, median/IQR, trung bình ± CI95, p-value Mann–Whitney và optimality gap theo thiết kế §I.7.
  - Vẽ chi phí–thời gian, thành công–thời gian, log–log, ablation và gap.
  - Xuất bảng CSV/LaTeX và dữ liệu Planner Arena.
- **Mốc**: 04/12 nhận đủ CSV từ Bảo (AS13); 05/12 chốt bảng/hình từ dữ liệu thật.
- **Bàn giao**: script trong `analysis/`, bảng ở `results/tables/`, hình ở `results/figures/` và dữ liệu Planner Arena; chuyển cho Khiêm kiểm tra tái lập 05–06/12.
- **Điều kiện hoàn thành**:
  - Đúng trên dữ liệu giả có đáp án biết trước
  - Nhận đầy đủ CSV từ Bảo ngày 04/12
  - Ra đủ bảng và hình, p-value, ablation và optimality gap từ toàn bộ dữ liệu thật chậm nhất 05/12; bàn giao cho Khiêm kiểm tra tái lập 05–06/12
  - File Planner Arena mở được trên plannerarena.org
- **Tham chiếu**: Thiết kế Phần I §I.7; SRS 2.1, NFR-2

## Giai đoạn 2 — Mở rộng + chuẩn bị tài liệu (07/12 – 13/12)

> Bắt đầu phần mở rộng theo lịch task sau khi ưu tiên xong việc core của mình; có thể chuẩn bị trước kết luận GO ngày 08/12. Nếu NO-GO: dừng task mở rộng, ghi lý do vào tracking và `bonus/SPIKE.md`; báo cáo chỉ nêu lý do dừng. Các điều kiện chạy đủ thí nghiệm dưới đây áp dụng khi GO.

### AS20 — Mở rộng: bài toán Panda & phân tích

- **Thời gian**: 12/12 – 13/12 *(bàn giao bài toán Panda sớm ngày 09/12)*
- **Phụ thuộc**: AS16
- **Việc cần làm**:
  - Chuyển bài MotionBenchMaker cho Panda 7 bậc tự do (3 môi trường × 5 bài) sang định dạng `.prob` đọc được trong C++ (bàn giao 09/12).
  - Đối chiếu C++/Python về tính hợp lệ của start, goal và đoạn thẳng start→goal theo thiết kế §II.3.
  - Khi GO và nhận dữ liệu từ AS16 (12/12): lập bảng theo Tbl. I của paper FCIT*, kiểm định và vẽ tỷ trọng thời gian kiểm tra va chạm.
- **Mốc**: 09/12 bàn giao bài toán; 12/12 nhận dữ liệu từ Bảo; 13/12 xong phân tích.
- **Bàn giao**: bài toán Panda cho Long/Bảo; script `analysis/bonus.py`, bảng/hình và nhận xét đối chiếu paper cho nhóm.
- **Điều kiện hoàn thành**:
  - Bàn giao bài toán Panda chậm nhất 09/12, kiểm tra va chạm khớp 100% với bản Python gốc
  - Bảng và biểu đồ ra từ dữ liệu thật, có nhận xét đối chiếu paper chậm nhất 13/12
- **Tham chiếu**: Thiết kế Phần II §II.3, §II.4

## Giai đoạn 3 — Báo cáo, slide, quay video (14/12 – 22/12)

### AS25 — Báo cáo + slide + trình bày: Kết quả & thống kê

- **Thời gian**: 14/12 – 22/12
- **Phụ thuộc**: AS11, AS17, AS18, AS20
- **Việc cần làm**: Viết mục báo cáo, làm slide và trình bày theo chủ đề ở đầu file; dùng kết quả đã chốt và dàn ý chung.
- **Mốc**: 18/12 có bản nháp + slide; 19/12 quay chung; 22/12 hoàn tất chỉnh sửa.
- **Bàn giao**: `report/sections/hoang.tex`, slide phần mình và phần quay trình bày cho người ghép/dựng được chốt ở kế hoạch tổng thể mục 6.
- **Điều kiện hoàn thành**:
  - Mục báo cáo đúng phạm vi được giao trong dàn ý, có lập luận, trích dẫn và hình/bảng phù hợp
  - Slide theo mẫu chung, có nội dung minh hoạ cho phần trình bày
  - Bản nháp mục báo cáo và slide hoàn tất ngày 18/12, phục vụ ghép bản nháp đủ 9 phần
  - Đã quay phần trình bày ≥ 4 phút trong buổi quay chung ngày 19/12, có hiển thị tên
  - Hoàn tất chỉnh sửa phần mình trước bản cuối ngày 22/12
- **Tham chiếu**: SRS 5.1, 5.2, 6.2; rubric
