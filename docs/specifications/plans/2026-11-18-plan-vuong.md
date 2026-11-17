# Kế hoạch công việc — Vương

* **Chủ đề trình bày**: Informed sampling — Lấy mẫu trực tiếp trong hyperellipsoid; chứng minh tập informed chứa mọi trạng thái cải thiện lời giải (5.1.1); xác suất rơi vào tập informed theo số chiều d (5.1.2); kiểm tra va chạm chính xác; demo animation cây và elip co lại.
* **Lịch tổng**: [kế hoạch tổng thể](2026-11-18-master-plan.md) · **Tiến độ**: [hướng dẫn tracking](2026-11-18-master-plan.md#tracking)
* **Tài liệu thiết kế**: [Phần I](../design/2026-11-17-part1-core-design.md) · [Phần II](../design/2026-11-17-part2-bonus-design.md) · [SRS](../../requirements/SRS.md)

> Đọc bảng tổng quan để xem lịch, mục **Cách bắt đầu** để làm ngay và từng task để kiểm tra đầu ra cần bàn giao. Bạn tự chọn cách triển khai, tuân theo interface trong tài liệu thiết kế.

## Tổng quan

| Mã | Giai đoạn | Việc | Thời gian |
| :---: | :---: | :--- | :---: |
| AS04 | 1 | Bộ kiểm tra va chạm | 20/11 – 23/11 |
| AS05 | 1 | Bộ lấy mẫu đều & lấy mẫu informed | 23/11 – 27/11 |
| AS06 | 1 | Animation cây mở rộng & elip informed | 27/11 – 03/12 |
| AS17 | 2 | Mẫu slide & kịch bản video | 07/12 – 13/12 |
| AS22 | 3 | Báo cáo + slide + trình bày: Informed sampling | 14/12 – 22/12 |

## Cách bắt đầu

Áp dụng [quy tắc làm độc lập](2026-11-18-master-plan.md#lam-doc-lap): dùng bản tạm/dữ liệu giả để bắt đầu và kiểm thử riêng. Task yêu cầu tích hợp chỉ hoàn thành khi chạy đạt với module/dữ liệu thật; ghi đầu vào còn thiếu vào tracking.

* **AS04, AS05**: có thể bắt đầu ngay theo interface đã chốt. Nếu `types.hpp` chưa có thì tự tạo `State<D>`/`Box<D>`; test bằng hộp và scene tự viết trong test.
* **AS06**: làm trên file dump giả đúng định dạng `--dump-tree` (thiết kế §I.5). Khi `imp_bench` có dump thật thì dựng lại video C1/C2 (mốc chung 03/12).
* **AS17**: không chờ nghiệm thu hay dàn ý; dựng mẫu từ 07/12 (hoặc sớm hơn), khớp bố cục với dàn ý khi có.
* **AS22**: viết trong `report/sections/vuong.tex`; có thể viết trước khi dàn ý và mẫu slide được chốt.

## Giai đoạn 1 — Hoàn tất core & thực nghiệm (18/11 – 06/12)

### AS04 — Bộ kiểm tra va chạm

- **Thời gian**: 20/11 – 23/11
- **Việc cần làm**: Kiểm tra va chạm cho vật cản hình hộp trong 2–4 chiều: một điểm, một đoạn thẳng (chính xác, không rời rạc hoá), khoảng cách tới vật cản/biên gần nhất, và đếm số lần kiểm tra.
- **Điều kiện hoàn thành**:
  - Đúng các ca biên: chạm đỉnh/cạnh, nằm trong hộp, đi qua khe hẹp
  - Bộ đếm chính xác; tính khoảng cách không làm tăng bộ đếm
  - Unit test của module chạy đạt
- **Tham chiếu**: Thiết kế Phần I §I.4.1; SRS FR-2

### AS05 — Bộ lấy mẫu đều & lấy mẫu informed

- **Thời gian**: 23/11 – 27/11
- **Việc cần làm**: Hai bộ lấy mẫu: đều trên toàn không gian, và đều bên trong hyperellipsoid informed xác định bởi start, goal và chi phí tốt nhất hiện tại (Thuật toán 2, paper Informed RRT*).
- **Điều kiện hoàn thành**:
  - `test_sampler` kiểm tra 100.000 mẫu khi đã có lời giải: 100% nằm trong không gian và thoả `‖x − x_s‖ + ‖x_g − x‖ ≤ c_best`
  - Kiểm tra tính đều theo thiết kế §I.8: ghi số mẫu/seed, tỉ lệ rơi vào nửa elip và ngưỡng sai lệch được dùng trong test (kỳ vọng xấp xỉ 0,5)
  - Không sinh NaN khi elip suy biến
  - Cùng seed cho cùng chuỗi mẫu
  - Unit test của module chạy đạt
- **Tham chiếu**: Thiết kế Phần I §I.4.4; SRS FR-3

### AS06 — Animation cây mở rộng & elip informed

- **Thời gian**: 27/11 – 03/12
- **Việc cần làm**: Dựng video animation quá trình mọc cây, rewire, đường đi tốt nhất và elip informed co lại, từ file ghi quá trình mà chương trình chạy thí nghiệm xuất ra.
- **Điều kiện hoàn thành**:
  - Có video MP4 cho C1 (nhiều vật cản) và C2 (hành lang hẹp), dựng từ dump thật
  - Video thể hiện cây mở rộng, rewire, đường tốt nhất và elip thay đổi theo `c_best`
  - Có lệnh dựng lại kèm scene, seed và file dump nguồn; phát thử được trước khi bàn giao cho nhóm
- **Tham chiếu**: Thiết kế Phần I §I.7; SRS 6.2

## Giai đoạn 2 — Mở rộng + chuẩn bị tài liệu (07/12 – 13/12)

### AS17 — Mẫu slide & kịch bản video

- **Thời gian**: 07/12 – 13/12
- **Việc cần làm**:
  - Làm mẫu slide chung và cách hiển thị tên người trình bày.
  - Viết kịch bản video 20–25 phút: thứ tự 5 phần, thời lượng mỗi người ≥ 4 phút và nội dung chính.
  - Chọn đoạn demo animation/kết quả minh hoạ cho từng phần.
- **Bàn giao**: file mẫu slide và kịch bản có thời lượng từng phần cho cả nhóm chậm nhất 13/12.
- **Điều kiện hoàn thành**:
  - Có file mẫu slide dùng chung, có trang mẫu cho lý thuyết, hình/bảng kết quả và tên người trình bày
  - Kịch bản có thời lượng từng phần, tổng 20–25 phút
  - Mỗi phần có demo hoặc kết quả minh hoạ
- **Tham chiếu**: SRS 6.2; rubric

## Giai đoạn 3 — Báo cáo, slide, quay video (14/12 – 22/12)

### AS22 — Báo cáo + slide + trình bày: Informed sampling

- **Thời gian**: 14/12 – 22/12
- **Việc cần làm**: Viết mục báo cáo, làm slide và trình bày theo chủ đề ở đầu file; dùng kết quả đã chốt và dàn ý chung.
- **Mốc**: 18/12 có bản nháp + slide; 19/12 quay chung; 22/12 hoàn tất chỉnh sửa.
- **Bàn giao**: `report/sections/vuong.tex`, slide phần mình và phần quay trình bày cho người ghép/dựng được chốt ở kế hoạch tổng thể mục 6.
- **Điều kiện hoàn thành**:
  - Mục báo cáo đúng phạm vi được giao trong dàn ý, có lập luận, trích dẫn và hình/bảng phù hợp
  - Slide theo mẫu chung, có nội dung minh hoạ cho phần trình bày
  - Bản nháp mục báo cáo và slide hoàn tất ngày 18/12, phục vụ ghép bản nháp đủ 9 phần
  - Đã quay phần trình bày ≥ 4 phút trong buổi quay chung ngày 19/12, có hiển thị tên
  - Hoàn tất chỉnh sửa phần mình trước bản cuối ngày 22/12
- **Tham chiếu**: SRS 5.1, 5.2, 6.2; rubric
