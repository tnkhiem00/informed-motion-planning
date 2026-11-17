# Kế hoạch công việc — Vương

* **Chủ đề trình bày**: Informed sampling — Lấy mẫu trực tiếp trong hyperellipsoid; chứng minh tập informed chứa mọi trạng thái cải thiện lời giải (5.1.1); xác suất rơi vào tập informed theo số chiều d (5.1.2); kiểm tra va chạm chính xác; demo animation cây và elip co lại.
* **Lịch tổng**: [master plan](2026-11-18-master-plan.md) · **Trạng thái**: `docs/Tracking_task.xlsm`
* **Design**: [Phần I](../design/2026-11-17-part1-core-design.md) · [Phần II](../design/2026-11-17-part2-bonus-design.md) · SRS `docs/requirements/SRS.md`

> File này mô tả **việc của bạn và điều kiện hoàn thành**. Cách làm chi tiết bạn tự lên kế hoạch dựa trên mô tả này và design. Điều **bắt buộc** khi code: tuân theo interface trong design để ghép được với người khác.

## Tổng quan

| Mã | Phase | Việc | Thời gian |
| :---: | :---: | :--- | :---: |
| AS04 | 1 | Bộ kiểm tra va chạm | 20/11 – 23/11 |
| AS05 | 1 | Bộ lấy mẫu đều & lấy mẫu informed | 23/11 – 27/11 |
| AS06 | 1 | Animation cây mở rộng & elip informed | 27/11 – 03/12 |
| AS17 | 2 | Template slide & kịch bản video | 07/12 – 13/12 |
| AS22 | 3 | Báo cáo + slide + trình bày: Informed sampling | 14/12 – 22/12 |

## Phase 1 — Hoàn tất core & thực nghiệm (18/11 – 06/12)

### AS04 — Bộ kiểm tra va chạm

- **Thời gian**: 20/11 – 23/11
- **Mô tả**: Kiểm tra va chạm cho vật cản hình hộp trong 2–4 chiều: một điểm, một đoạn thẳng (chính xác, không rời rạc hoá), khoảng cách tới vật cản/biên gần nhất, và đếm số lần kiểm tra.
- **Điều kiện hoàn thành**:
  - Đúng các ca biên: chạm đỉnh/cạnh, nằm trong hộp, đi qua khe hẹp
  - Bộ đếm chính xác; tính khoảng cách không làm tăng bộ đếm
  - Có unit test
- **Tham chiếu**: spec Phần I §I.4.1; SRS FR-2

### AS05 — Bộ lấy mẫu đều & lấy mẫu informed

- **Thời gian**: 23/11 – 27/11
- **Mô tả**: Hai bộ lấy mẫu: đều trên toàn không gian, và đều bên trong hyperellipsoid informed xác định bởi start, goal và chi phí tốt nhất hiện tại (Thuật toán 2, paper Informed RRT*).
- **Điều kiện hoàn thành**:
  - 100% mẫu nằm trong elip và trong không gian; phân bố đều (kiểm tra thô)
  - Không sinh NaN khi elip suy biến
  - Cùng seed cho cùng chuỗi mẫu
  - Có unit test
- **Tham chiếu**: spec Phần I §I.4.4; SRS FR-3

### AS06 — Animation cây mở rộng & elip informed

- **Thời gian**: 27/11 – 03/12
- **Mô tả**: Dựng video animation quá trình mọc cây, rewire, đường đi tốt nhất và elip informed co lại, từ file ghi quá trình mà chương trình chạy thí nghiệm xuất ra.
- **Điều kiện hoàn thành**:
  - Có video cho lớp nhiều vật cản và hành lang hẹp
  - Video phát được, dùng được cho demo
- **Tham chiếu**: spec Phần I §I.7; SRS 6.2


## Phase 2 — Mở rộng + chuẩn bị tài liệu (07/12 – 13/12)

### AS17 — Template slide & kịch bản video

- **Thời gian**: 07/12 – 13/12
- **Mô tả**: Làm template slide chung và kịch bản video 20–25 phút: thứ tự 5 phần, thời lượng mỗi người (≥ 4 phút), nội dung chính từng phần, các đoạn demo animation/kết quả sẽ chiếu, cách hiển thị tên người trình bày.
- **Điều kiện hoàn thành**:
  - Có template slide
  - Kịch bản có thời lượng từng phần, tổng 20–25 phút
  - Mỗi phần có demo hoặc kết quả minh hoạ
- **Tham chiếu**: SRS 6.2; rubric


## Phase 3 — Báo cáo, slide, quay video (14/12 – 22/12)

### AS22 — Báo cáo + slide + trình bày: Informed sampling

- **Thời gian**: 14/12 – 22/12
- **Mô tả**: Viết các mục báo cáo, làm slide và trình bày (≥ 4 phút) phần: Lấy mẫu trực tiếp trong hyperellipsoid; chứng minh tập informed chứa mọi trạng thái cải thiện lời giải (5.1.1); xác suất rơi vào tập informed theo số chiều d (5.1.2); kiểm tra va chạm chính xác; demo animation cây và elip co lại.
- **Điều kiện hoàn thành**:
  - Mục báo cáo hoàn chỉnh theo dàn ý, có chứng minh/lập luận và hình/bảng cần thiết
  - Slide theo template
  - Bản nháp mục báo cáo và slide hoàn tất ngày 18/12, phục vụ ghép bản nháp đủ 9 phần
  - Đã quay phần trình bày trong buổi quay chung ngày 19/12
  - Hoàn tất chỉnh sửa phần mình trước bản final ngày 22/12
- **Tham chiếu**: SRS 5.1, 5.2, 6.2; rubric

## Phụ thuộc

| Việc | Phụ thuộc vào / ai cần bạn | Gợi ý |
| :--- | :--- | :--- |
| Va chạm, lấy mẫu | Khung dự án (Bảo, 19/11) | Độc lập hoàn toàn sau 19/11. |
| Người chờ bạn | Long cần bộ va chạm (23/11) và bộ lấy mẫu (27/11); Bảo (baseline) và Hoàng (c*) cần bộ va chạm | Ưu tiên bộ va chạm đúng hạn 23/11. |
| Animation | File ghi quá trình mọc cây từ chương trình chạy thí nghiệm (Bảo, 26/11) + thuật toán (Long, 28/11) | Viết trước trên file ghi giả đúng định dạng. |
| Template slide & kịch bản | Không | Độc lập. |
