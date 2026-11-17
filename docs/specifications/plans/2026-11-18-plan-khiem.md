# Kế hoạch công việc — Khiêm

* **Chủ đề trình bày**: Bài toán, cấu trúc dữ liệu & độ phức tạp — Tổng quan các hướng tiếp cận; định nghĩa hình thức, độ khó PSPACE-hard (5.2.1); kd-tree và bán kính r_n → O(log n) láng giềng (5.1.3); độ phức tạp thời gian/bộ nhớ mỗi vòng lặp (5.2.3); kiểm chứng bằng đồ thị log–log và profiling (5.2.4).
* **Lịch tổng**: [master plan](2026-11-18-master-plan.md) · **Trạng thái**: `docs/Tracking_task.xlsm`
* **Design**: [Phần I](../design/2026-11-17-part1-core-design.md) · [Phần II](../design/2026-11-17-part2-bonus-design.md) · SRS `docs/requirements/SRS.md`

> File này mô tả **việc của bạn và điều kiện hoàn thành**. Cách làm chi tiết bạn tự lên kế hoạch dựa trên mô tả này và design. Điều **bắt buộc** khi code: tuân theo interface trong design để ghép được với người khác.

## Tổng quan

| Mã | Phase | Việc | Thời gian |
| :---: | :---: | :--- | :---: |
| AS01 | 1 | kd-tree | 20/11 – 24/11 |
| AS02 | 1 | Cây tìm đường | 24/11 – 26/11 |
| AS03 | 1 | Profiling core & kiểm tra tái lập, nghiệm thu Phần I | 02/12 – 06/12 |
| AS16 | 2 | Dàn ý báo cáo | 07/12 – 13/12 |
| AS21 | 3 | Báo cáo + slide + trình bày: Bài toán, cấu trúc dữ liệu & độ phức tạp | 14/12 – 22/12 |

## Phase 1 — Hoàn tất core & thực nghiệm (18/11 – 06/12)

### AS01 — kd-tree

- **Thời gian**: 20/11 – 24/11
- **Mô tả**: kd-tree hỗ trợ thêm điểm liên tục, tìm điểm gần nhất và mọi điểm trong một bán kính; tự cân bằng lại định kỳ để giữ độ sâu O(log n).
- **Điều kiện hoàn thành**:
  - Khớp 100% với tìm kiếm vét cạn trên 10.000 điểm, d = 2, 3, 4
  - Đúng trước và sau cân bằng lại; xử lý điểm trùng, cây rỗng
  - Có unit test
- **Tham chiếu**: spec Phần I §I.4.2; SRS FR-1.1–1.2

### AS02 — Cây tìm đường

- **Thời gian**: 24/11 – 26/11
- **Mô tả**: Cây lưu quan hệ cha–con và chi phí từ gốc; khi đổi cha thì cập nhật chi phí cho toàn bộ nhánh con; trích xuất đường đi về gốc.
- **Điều kiện hoàn thành**:
  - Không bao giờ có chu trình; chi phí mỗi nút = chi phí cha + độ dài cạnh sau mọi thao tác
  - Có unit test
- **Tham chiếu**: spec Phần I §I.4.3; SRS FR-1.3

### AS03 — Profiling core & kiểm tra tái lập, nghiệm thu Phần I

- **Thời gian**: 02/12 – 06/12
- **Mô tả**: Viết `scripts/profile.sh`, chạy `perf record` một run dài trên mỗi lớp C1/C2/C3 trong 02–04/12; lưu planner, scene, seed, lệnh, cấu hình Release và thời lượng cùng `perf.data`, báo cáo `perf report --stdio` trong `results/profiling/`. Chạy profiling trên máy riêng hoặc khác thời điểm benchmark. Ngày 05–06/12, clone sạch trên máy không viết pipeline, chạy theo README để tái lập toàn bộ bảng/hình; kiểm tra đủ đầu ra Phần I và ghi biên bản nghiệm thu.
- **Điều kiện hoàn thành**:
  - Script profiling chạy lại được; đủ ba profile C1/C2/C3, metadata và nhận xét hàm tốn CPU nhất chậm nhất 04/12
  - Tests đạt; có đủ dữ liệu thực nghiệm + ablation, bảng/hình, p-value và animation theo thiết kế §I.9
  - Tái lập đầy đủ đạt trên máy thành viên khác trước khi nghiệm thu ngày 06/12
  - Ghi rõ đạt/chưa đạt từng tiêu chí; có lỗi thì giao xử lý và kiểm tra lại. Chỉ chuyển Phase 2 khi tất cả tiêu chí đạt
- **Tham chiếu**: spec Phần I §I.7, §I.9; SRS 5.2.4, 6.1


## Phase 2 — Mở rộng + chuẩn bị tài liệu (07/12 – 13/12)

### AS16 — Dàn ý báo cáo

- **Thời gian**: 07/12 – 13/12
- **Mô tả**: Lập dàn ý báo cáo LaTeX đủ 9 phần theo SRS (người viết, nội dung chính, bảng ký hiệu, hình/bảng lấy từ kết quả đã chốt ở Phase 1 và phần mở rộng nếu có); dựng khung LaTeX biên dịch được.
- **Điều kiện hoàn thành**:
  - Khung LaTeX biên dịch ra PDF
  - Mỗi mục có người phụ trách và gạch đầu dòng nội dung
  - Có bảng ký hiệu chung
- **Tham chiếu**: SRS 6.2; rubric


## Phase 3 — Báo cáo, slide, quay video (14/12 – 22/12)

### AS21 — Báo cáo + slide + trình bày: Bài toán, cấu trúc dữ liệu & độ phức tạp

- **Thời gian**: 14/12 – 22/12
- **Mô tả**: Viết các mục báo cáo, làm slide và trình bày (≥ 4 phút) phần: Tổng quan các hướng tiếp cận; định nghĩa hình thức, độ khó PSPACE-hard (5.2.1); kd-tree và bán kính r_n → O(log n) láng giềng (5.1.3); độ phức tạp thời gian/bộ nhớ mỗi vòng lặp (5.2.3); kiểm chứng bằng đồ thị log–log và profiling (5.2.4).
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
| kd-tree, cây | Khung dự án (Bảo, 19/11) | Độc lập hoàn toàn sau 19/11. |
| Người chờ bạn | Long cần kd-tree (24/11) và cây (26/11) | Xong phần nào merge phần đó. |
| Profiling core | Thuật toán, benchmark và tham số chốt 30/11 | Đo 02–04/12; tránh chạy đồng thời benchmark trên cùng máy. |
| Kiểm tra tái lập | Bảo bàn giao dữ liệu 04/12; Hoàng chốt bảng/hình 05/12; animation Vương 03/12 | Chạy clone sạch 05–06/12, nghiệm thu 06/12. |
| Dàn ý báo cáo | Không | Độc lập; dựa trên bảng chủ đề trình bày trong master plan. |
