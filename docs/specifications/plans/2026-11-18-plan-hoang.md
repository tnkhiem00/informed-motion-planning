# Kế hoạch công việc — Hoàng

* **Chủ đề trình bày**: Kết quả & thống kê — Tỉ lệ thành công, thời gian tới lời giải đầu, đường cong chi phí–thời gian, kiểm định Mann–Whitney và p-value; optimality gap so với c* (5.2.6); so sánh với kết quả trong paper.
* **Lịch tổng**: [master plan](2026-11-18-master-plan.md) · **Trạng thái**: `docs/Tracking_task.xlsm`
* **Design**: [Phần I](../design/2026-11-17-part1-core-design.md) · [Phần II](../design/2026-11-17-part2-bonus-design.md) · SRS `docs/requirements/SRS.md`

> File này mô tả **việc của bạn và điều kiện hoàn thành**. Cách làm chi tiết bạn tự lên kế hoạch dựa trên mô tả này và design. Điều **bắt buộc** khi code: tuân theo interface trong design để ghép được với người khác.

## Tổng quan

| Mã | Phase | Việc | Thời gian |
| :---: | :---: | :--- | :---: |
| AS13 | 1 | Bộ bài toán 3 lớp | 20/11 – 25/11 |
| AS14 | 1 | Công cụ tính c* tối ưu (2D) | 22/11 – 25/11 |
| AS15 | 1 | Thống kê & đồ thị | 25/11 – 05/12 |
| AS20 | 2 | Mở rộng: bài toán Panda & phân tích | 08/12 – 13/12 |
| AS25 | 3 | Báo cáo + slide + trình bày: Kết quả & thống kê | 14/12 – 22/12 |

## Phase 1 — Hoàn tất core & thực nghiệm (18/11 – 06/12)

### AS13 — Bộ bài toán 3 lớp

- **Thời gian**: 20/11 – 25/11
- **Mô tả**: Sinh bài toán cho 3 lớp (nhiều vật cản 2D, hành lang hẹp nhiều độ rộng khe, nhiều chiều 2–4D) với seed cố định, tách tập tinh chỉnh và tập đánh giá, lưu vào repo.
- **Điều kiện hoàn thành**:
  - Chạy lại cho kết quả y hệt
  - Mọi bài 2D có lời giải (kiểm bằng công cụ c*)
- **Tham chiếu**: spec Phần I §I.6; SRS FR-6

### AS14 — Công cụ tính c* tối ưu (2D)

- **Thời gian**: 22/11 – 25/11
- **Mô tả**: Tính chi phí đường đi tối ưu thật c* cho bản đồ 2D bằng đồ thị tầm nhìn + Dijkstra, dùng lại bộ kiểm tra va chạm của nhóm, để tính optimality gap.
- **Điều kiện hoàn thành**:
  - Đúng với các bài tính tay được
  - Trả `inf` khi không có đường
  - Có unit test
- **Tham chiếu**: spec Phần I §I.4.8; SRS 5.2.6

### AS15 — Thống kê & đồ thị

- **Thời gian**: 25/11 – 05/12
- **Mô tả**: Đọc toàn bộ CSV, tính tỉ lệ thành công (kèm khoảng tin cậy), thời gian tới lời giải đầu, median/IQR, trung bình ± CI95, p-value Mann–Whitney, optimality gap; vẽ chi phí–thời gian, thành công–thời gian, log–log, ablation, gap; xuất bảng LaTeX và dữ liệu Planner Arena.
- **Điều kiện hoàn thành**:
  - Đúng trên dữ liệu giả có đáp án biết trước
  - Pipeline phân tích chạy thử được ngày 01/12; nhận đầy đủ CSV từ Bảo ngày 04/12
  - Ra đủ bảng và hình, p-value, ablation và optimality gap từ toàn bộ dữ liệu thật chậm nhất 05/12; bàn giao cho Khiêm kiểm tra tái lập 05–06/12
  - File Planner Arena mở được trên plannerarena.org
- **Tham chiếu**: spec Phần I §I.7; SRS 2.1, NFR-2


## Phase 2 — Mở rộng + chuẩn bị tài liệu (07/12 – 13/12)

> Chỉ bắt đầu phần mở rộng sau nghiệm thu Phần I ngày 06/12. Core, thí nghiệm và kết quả đã bàn giao ở Phase 1; Phase 2 dành cho phần mở rộng. NO-GO VAMP ngày 08/12 thì bỏ phần mở rộng.

### AS20 — Mở rộng: bài toán Panda & phân tích

- **Thời gian**: 08/12 – 13/12
- **Mô tả**: Chuyển các bài MotionBenchMaker (Panda 7 bậc tự do, 3 môi trường × 5 bài) sang định dạng nhóm dùng và đọc được trong C++ chậm nhất 09/12; nhận đủ dữ liệu thực nghiệm ngày 12/12, hoàn tất phân tích ngày 13/12: lập bảng theo bố cục Tbl. I của paper FCIT*, kiểm định, biểu đồ tỷ trọng thời gian kiểm tra va chạm.
- **Điều kiện hoàn thành**:
  - Bàn giao bài toán Panda chậm nhất 09/12, kiểm tra va chạm khớp 100% với bản Python gốc
  - Bảng và biểu đồ ra từ dữ liệu thật, có nhận xét đối chiếu paper chậm nhất 13/12
- **Tham chiếu**: spec Phần II §II.3, §II.4


## Phase 3 — Báo cáo, slide, quay video (14/12 – 22/12)

### AS25 — Báo cáo + slide + trình bày: Kết quả & thống kê

- **Thời gian**: 14/12 – 22/12
- **Mô tả**: Viết các mục báo cáo, làm slide và trình bày (≥ 4 phút) phần: Tỉ lệ thành công, thời gian tới lời giải đầu, đường cong chi phí–thời gian, kiểm định Mann–Whitney và p-value; optimality gap so với c* (5.2.6); so sánh với kết quả trong paper.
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
| Bộ bài toán | Công cụ c* của chính bạn để kiểm tra lời giải | Độc lập. |
| Công cụ c* | Va chạm (Vương, 23/11) |  |
| Thống kê & đồ thị | Không (dùng CSV giả đúng định dạng) | Dữ liệu chạy thử 01/12; toàn bộ CSV 04/12; chốt kết quả 05/12. |
| Bài toán Panda & phân tích | Kết luận GO (Bảo, 08/12); dữ liệu đầy đủ từ Bảo 12/12 | Viết phân tích trên CSV giả trước. |
