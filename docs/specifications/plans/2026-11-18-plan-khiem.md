# Kế hoạch công việc — Khiêm

* **Chủ đề trình bày**: Bài toán, cấu trúc dữ liệu & độ phức tạp — Tổng quan các hướng tiếp cận; định nghĩa hình thức, độ khó PSPACE-hard (5.2.1); kd-tree và bán kính r_n → O(log n) láng giềng (5.1.3); độ phức tạp thời gian/bộ nhớ mỗi vòng lặp (5.2.3); kiểm chứng bằng đồ thị log–log và profiling (5.2.4).
* **Lịch tổng**: [kế hoạch tổng thể](2026-11-18-master-plan.md) · **Tiến độ**: [hướng dẫn tracking](2026-11-18-master-plan.md#tracking)
* **Tài liệu thiết kế**: [Phần I](../design/2026-11-17-part1-core-design.md) · [Phần II](../design/2026-11-17-part2-bonus-design.md) · [SRS](../../requirements/SRS.md)

> Đọc bảng tổng quan để xem lịch, mục **Cách bắt đầu** để làm ngay và từng task để kiểm tra đầu ra cần bàn giao. Bạn tự chọn cách triển khai, tuân theo interface trong tài liệu thiết kế.

## Tổng quan

| Mã | Giai đoạn | Việc | Thời gian | Phụ thuộc |
| :---: | :---: | :--- | :---: | :--- |
| AS03 | 1 | kd-tree | 20/11 – 23/11 | AS01 |
| AS10 | 1 | Cây tìm đường | 20/11 – 22/11 | AS01 |
| AS15 | 1 | Profiling core & kiểm tra tái lập, nghiệm thu Phần I | 04/12 – 06/12 | AS11, AS12, AS13 |
| AS17 | 2 | Dàn ý báo cáo | 07/12 – 08/12 | — |
| AS21 | 3 | Báo cáo + slide + trình bày: Bài toán, cấu trúc dữ liệu & độ phức tạp | 14/12 – 22/12 | AS15, AS17, AS18 |

## Cách bắt đầu

Áp dụng [quy tắc làm độc lập](2026-11-18-master-plan.md#lam-doc-lap): dùng bản tạm/dữ liệu giả để bắt đầu và kiểm thử riêng. Task yêu cầu tích hợp chỉ hoàn thành khi chạy đạt với module/dữ liệu thật; ghi đầu vào còn thiếu vào tracking.

* **AS03, AS10**: có thể bắt đầu ngay theo interface đã chốt. Nếu `types.hpp` chưa có thì tự tạo `State<D>`; test bằng điểm ngẫu nhiên.
* **AS15** *(task ghép)*: viết sẵn `scripts/profile.sh` và checklist nghiệm thu từ trước; chạy profiling C1/C2/C3 ngày 04/12 và tái lập/nghiệm thu 05–06/12 trên `phase1-core` đã ghép đủ AS11, AS12, AS13.
* **AS17**: dựng dàn ý và khung LaTeX trong 07–08/12; hình/bảng thật điền sau.
* **AS21**: viết trong `report/sections/khiem.tex`; có thể viết trước khi dàn ý và mẫu slide được chốt, chỉnh định dạng khi chúng được merge.

## Giai đoạn 1 — Hoàn tất core & thực nghiệm (18/11 – 06/12)

### AS03 — kd-tree

- **Thời gian**: 20/11 – 23/11
- **Phụ thuộc**: AS01
- **Việc cần làm**: kd-tree hỗ trợ thêm điểm liên tục, tìm điểm gần nhất và mọi điểm trong một bán kính; tự cân bằng lại định kỳ để giữ độ sâu O(log n).
- **Điều kiện hoàn thành**:
  - Khớp 100% với tìm kiếm vét cạn trên 10.000 điểm, d = 2, 3, 4
  - Đúng trước và sau cân bằng lại; xử lý điểm trùng, cây rỗng
  - Unit test của module chạy đạt
- **Tham chiếu**: Thiết kế Phần I §I.4.2; SRS FR-1.1–1.2

### AS10 — Cây tìm đường

- **Thời gian**: 20/11 – 22/11
- **Phụ thuộc**: AS01
- **Việc cần làm**: Cây lưu quan hệ cha–con và chi phí từ gốc; khi đổi cha thì cập nhật chi phí cho toàn bộ nhánh con; trích xuất đường đi về gốc.
- **Điều kiện hoàn thành**:
  - Không bao giờ có chu trình; chi phí mỗi nút = chi phí cha + độ dài cạnh sau mọi thao tác
  - Unit test của module chạy đạt
- **Tham chiếu**: Thiết kế Phần I §I.4.3; SRS FR-1.3

### AS15 — Profiling core & kiểm tra tái lập, nghiệm thu Phần I

- **Thời gian**: 04/12 – 06/12
- **Phụ thuộc**: AS11, AS12, AS13
- **Việc cần làm**:
  - Viết `scripts/profile.sh`, chạy `perf record` một lần chạy dài cho mỗi lớp C1/C2/C3; dùng máy riêng hoặc chạy khác thời điểm benchmark.
  - Lưu `perf.data`, báo cáo `perf report --stdio` và metadata: planner, scene, seed, lệnh, cấu hình Release, thời lượng.
  - Phối hợp thành viên không viết pipeline clone sạch trên máy khác, làm theo README để tái lập toàn bộ bảng/hình.
  - Kiểm đủ đầu ra theo thiết kế §I.9, ghi biên bản đạt/chưa đạt; giao lỗi cho chủ module và kiểm tra lại.
- **Mốc**: 04/12 profiling; 05–06/12 tái lập và nghiệm thu core.
- **Bàn giao**: `results/profiling/` gồm ba profile, metadata và nhận xét hàm tốn CPU nhất; biên bản nghiệm thu cho nhóm.
- **Điều kiện hoàn thành**:
  - Script profiling chạy lại được; đủ ba profile C1/C2/C3, metadata và nhận xét hàm tốn CPU nhất chậm nhất 04/12
  - Tests đạt; có đủ dữ liệu thực nghiệm + ablation, bảng/hình, p-value và animation theo thiết kế §I.9
  - Tái lập đầy đủ đạt trên máy thành viên khác trước khi nghiệm thu ngày 06/12
  - Ghi rõ đạt/chưa đạt từng tiêu chí; có lỗi thì giao xử lý và kiểm tra lại. Chỉ nghiệm thu và merge core vào `main` khi tất cả tiêu chí đạt; việc chuẩn bị giai đoạn sau áp dụng theo kế hoạch tổng thể
- **Tham chiếu**: Thiết kế Phần I §I.7, §I.9; SRS 5.2.4, 6.1

## Giai đoạn 2 — Mở rộng + chuẩn bị tài liệu (07/12 – 13/12)

### AS17 — Dàn ý báo cáo

- **Thời gian**: 07/12 – 08/12
- **Phụ thuộc**: —
- **Việc cần làm**:
  - Lập dàn ý đủ 9 phần theo SRS; ghi người viết, nội dung chính và hình/bảng cần dùng cho mỗi mục.
  - Dựng khung LaTeX biên dịch được, dùng kết quả core và phần mở rộng đã chốt nếu có.
  - Thống nhất bảng ký hiệu và cách ghép các file `report/sections/<tên>.tex`.
- **Bàn giao**: dàn ý, bảng ký hiệu và khung `report/` cho cả nhóm chậm nhất 08/12.
- **Điều kiện hoàn thành**:
  - Khung LaTeX biên dịch ra PDF
  - Mỗi mục có người phụ trách và gạch đầu dòng nội dung
  - Có bảng ký hiệu chung
- **Tham chiếu**: SRS 6.2; rubric

## Giai đoạn 3 — Báo cáo, slide, quay video (14/12 – 22/12)

### AS21 — Báo cáo + slide + trình bày: Bài toán, cấu trúc dữ liệu & độ phức tạp

- **Thời gian**: 14/12 – 22/12
- **Phụ thuộc**: AS15, AS17, AS18
- **Việc cần làm**: Viết mục báo cáo, làm slide và trình bày theo chủ đề ở đầu file; dùng kết quả đã chốt và dàn ý chung.
- **Mốc**: 18/12 có bản nháp + slide; 19/12 quay chung; 22/12 hoàn tất chỉnh sửa.
- **Bàn giao**: `report/sections/khiem.tex`, slide phần mình và phần quay trình bày cho người ghép/dựng được chốt ở kế hoạch tổng thể mục 6.
- **Điều kiện hoàn thành**:
  - Mục báo cáo đúng phạm vi được giao trong dàn ý, có lập luận, trích dẫn và hình/bảng phù hợp
  - Slide theo mẫu chung, có nội dung minh hoạ cho phần trình bày
  - Bản nháp mục báo cáo và slide hoàn tất ngày 18/12, phục vụ ghép bản nháp đủ 9 phần
  - Đã quay phần trình bày ≥ 4 phút trong buổi quay chung ngày 19/12, có hiển thị tên
  - Hoàn tất chỉnh sửa phần mình trước bản cuối ngày 22/12
- **Tham chiếu**: SRS 5.1, 5.2, 6.2; rubric
