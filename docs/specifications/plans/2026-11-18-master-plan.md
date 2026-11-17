# Master Plan — BTL Đề tài 1: Informed & Batch Sampling-based Planning

* **Thời gian**: 18/11/2026 → 22/12/2026 (3 phase) · 23/12 – 25/12 dự phòng · **nộp LMS chậm nhất 25/12/2026**.
* **Nhóm**: Khiêm (trưởng nhóm), Vương, Long, Bảo, Hoàng.
* **Design**: [Phần I — Bắt buộc](../design/2026-11-17-part1-core-design.md) · [Phần II — Mở rộng](../design/2026-11-17-part2-bonus-design.md) · SRS `docs/requirements/SRS.md`.
* **Việc của từng người** (mô tả + điều kiện hoàn thành): `2026-11-18-plan-<tên>.md` trong thư mục này. **Trạng thái**: `docs/Tracking_task.xlsm` (mã `ASxx` dùng chung).

## 1. Lộ trình

| Phase | Thời gian | Trọng tâm |
| :--- | :---: | :--- |
| **1 — Hoàn tất core & thực nghiệm** | 18/11 – 06/12 (19 ngày) | Hoàn tất code, kiểm thử, tuning, toàn bộ thí nghiệm và ablation, thống kê, animation, profiling và kiểm tra tái lập; nghiệm thu core ngày 06/12 |
| **2 — Mở rộng + chuẩn bị tài liệu** | 07/12 – 13/12 (1 tuần) | 3 người làm FCIT\*/VAMP nếu core đã nghiệm thu; Khiêm lập dàn ý báo cáo; Vương làm template slide + kịch bản video; hoàn tất kết quả mở rộng trong phase này |
| **3 — Báo cáo, slide, quay video** | 14/12 – 22/12 (9 ngày) | Mỗi người viết mục báo cáo, làm slide và trình bày phần mình; quay chung |
| **Dự phòng** | 23/12 – 25/12 (3 ngày) | Chỉ xử lý việc trễ hoặc lỗi; nộp LMS chậm nhất 25/12 |

## 2. Chủ đề trình bày — trục phân công

Mỗi người phải tự trình bày phần mình phụ trách (≥ 4 phút, rubric *Video thuyết trình* 25%). Vì vậy việc được chia theo **chủ đề trình bày**: ai code phần nào thì viết lý thuyết và trình bày phần đó. 5 chủ đề phủ đủ rubric *Tổng quan*, *Phân tích & thiết kế thuật toán*, *Thực nghiệm* và *Mở rộng*.

| Người | Chủ đề trình bày | Nội dung lý thuyết / kết quả phải trình bày |
| :--- | :--- | :--- |
| **Khiêm** | Bài toán, cấu trúc dữ liệu & độ phức tạp | Tổng quan các hướng tiếp cận; định nghĩa hình thức, độ khó PSPACE-hard (5.2.1); kd-tree và bán kính r_n → O(log n) láng giềng (5.1.3); độ phức tạp thời gian/bộ nhớ mỗi vòng lặp (5.2.3); kiểm chứng bằng đồ thị log–log và profiling (5.2.4). |
| **Vương** | Informed sampling | Lấy mẫu trực tiếp trong hyperellipsoid; chứng minh tập informed chứa mọi trạng thái cải thiện lời giải (5.1.1); xác suất rơi vào tập informed theo số chiều d (5.1.2); kiểm tra va chạm chính xác; demo animation cây và elip co lại. |
| **Long** | RRT* & Informed RRT* | Mã giả và vòng lặp Sample–Nearest–Steer–Near–ChooseParent–Rewire; tính đúng, bất biến vòng lặp, điều kiện dừng (5.2.2); probabilistic completeness vs asymptotic optimality (5.1.4); lựa chọn thiết kế và tham số. |
| **Bảo** | Thiết kế thực nghiệm, baseline & phần mở rộng | 3 lớp bài toán, tập tinh chỉnh/đánh giá, baseline OMPL RRT-Connect và cách đảm bảo công bằng, ablation (5.2.5), tái lập; phần mở rộng FCIT* trên Panda và tỷ trọng thời gian kiểm tra va chạm. |
| **Hoàng** | Kết quả & thống kê | Tỉ lệ thành công, thời gian tới lời giải đầu, đường cong chi phí–thời gian, kiểm định Mann–Whitney và p-value; optimality gap so với c* (5.2.6); so sánh với kết quả trong paper. |

## 3. Phase 1 — Hoàn tất core & thực nghiệm (18/11 – 06/12)

Phase 1 bàn giao trọn phần core: code, kiểm thử, tuning, thí nghiệm chính + ablation, dữ liệu, bảng/hình, animation, profiling và tái lập trên máy khác. Chưa viết báo cáo ở phase này.

Mốc nội bộ: 30/11 chốt tham số; 01/12 chạy thử pipeline; 01–04/12 chạy đủ thí nghiệm; 02–04/12 profiling trên máy riêng hoặc khác thời điểm benchmark; 05/12 chốt bảng/hình; 05–06/12 kiểm tra tái lập và nghiệm thu. Chạy thử ngày 01/12 không phải cổng sang Phase 2.

| Người | Việc | Mã |
| :--- | :--- | :---: |
| **Khiêm** | kd-tree; Cây tìm đường; Profiling core & kiểm tra tái lập, nghiệm thu Phần I | AS01, AS02, AS03 |
| **Vương** | Bộ kiểm tra va chạm; Bộ lấy mẫu đều & lấy mẫu informed; Animation cây mở rộng & elip informed | AS04, AS05, AS06 |
| **Long** | RRT* & Informed RRT*; Tinh chỉnh tham số | AS07, AS08 |
| **Bảo** | Khung dự án & đọc bài toán; Chương trình chạy thí nghiệm & CSV; Baseline OMPL RRT-Connect; Chạy hàng loạt, tái lập 1 lệnh, README, chạy thí nghiệm | AS09, AS10, AS11, AS12 |
| **Hoàng** | Bộ bài toán 3 lớp; Công cụ tính c* tối ưu (2D); Thống kê & đồ thị | AS13, AS14, AS15 |

## 4. Phase 2 — Mở rộng + chuẩn bị tài liệu (07/12 – 13/12)

Chỉ bắt đầu Phase 2 sau khi core nghiệm thu ngày **06/12**, gồm cả thí nghiệm đầy đủ và bảng/hình. Ngày **08/12** chốt GO/NO-GO cho VAMP; nếu NO-GO thì bỏ phần mở rộng, giữ lịch báo cáo và video. Hoàn tất triển khai VAMP và chuyển bài toán trước 10/12, chạy thí nghiệm mở rộng xong 12/12, phân tích và nghiệm thu phần mở rộng ngày 13/12. Nếu core chưa đạt ngày 06/12, không khởi động bonus; nhóm ghi nhận mốc trễ và chốt lại kế hoạch khắc phục trước khi chuyển phase.

| Người | Việc | Mã |
| :--- | :--- | :---: |
| **Khiêm** | Dàn ý báo cáo | AS16 |
| **Vương** | Template slide & kịch bản video | AS17 |
| **Long** | Mở rộng: tích hợp VAMP & bộ đo va chạm | AS18 |
| **Bảo** | Mở rộng: kiểm tra khả thi VAMP & chạy thí nghiệm Panda | AS19 |
| **Hoàng** | Mở rộng: bài toán Panda & phân tích | AS20 |

## 5. Phase 3 — Báo cáo, slide, quay video (14/12 – 22/12)

Mỗi người viết mục báo cáo + slide + trình bày theo chủ đề ở mục 2, bám dàn ý và kịch bản từ Phase 2. Hạn chung: bản nháp đủ 9 phần và slide ngày **18/12**, quay chung **19/12**, hoàn tất bản final **22/12**.

| Người | Việc | Mã |
| :--- | :--- | :---: |
| **Khiêm** | Báo cáo + slide + trình bày: Bài toán, cấu trúc dữ liệu & độ phức tạp | AS21 |
| **Vương** | Báo cáo + slide + trình bày: Informed sampling | AS22 |
| **Long** | Báo cáo + slide + trình bày: RRT* & Informed RRT* | AS23 |
| **Bảo** | Báo cáo + slide + trình bày: Thiết kế thực nghiệm, baseline & phần mở rộng | AS24 |
| **Hoàng** | Báo cáo + slide + trình bày: Kết quả & thống kê | AS25 |

## 6. Checkpoint trên timeline

Các việc ghép/hoàn thiện chung (ghép báo cáo, dựng video, tag bản final…) là **checkpoint**, chưa phân công — sẽ assign khi tới gần.

| Ngày | Checkpoint |
| :---: | :--- |
| 30/11 | Chốt tham số trên tuning set, lưu cấu hình và không gian tham số đã thử |
| 01/12 | Chạy thử pipeline đầu–cuối để kiểm tra trước đợt thực nghiệm đầy đủ |
| 04/12 | Chạy xong thí nghiệm core đầy đủ + ablation; profiling C1/C2/C3 có kết quả |
| 05/12 | Chốt bảng/hình, p-value, optimality gap và animation C1/C2 |
| 06/12 | Nghiệm thu Phần I: tests đạt; dữ liệu và kết quả đầy đủ; profiling; tái lập trên máy thành viên khác. Đạt mới chuyển sang Phase 2 |
| 08/12 | Kết luận GO/NO-GO VAMP; NO-GO thì bỏ phần mở rộng |
| 10/12 | Hoàn tất tích hợp VAMP, bộ đo và chuyển bài toán Panda |
| 12/12 | Chạy xong toàn bộ thí nghiệm mở rộng, gồm đo overhead |
| 13/12 | Nghiệm thu kết quả mở rộng (nếu làm); có dàn ý + khung báo cáo, template slide và kịch bản video |
| 18/12 | Bản nháp báo cáo đủ 9 phần + slide đầy đủ — người ghép: phân công sau |
| 19/12 | Buổi quay video chung cả nhóm |
| 22/12 | Video dựng xong và đăng công khai; báo cáo bản final; tag repo — người phụ trách: phân công sau |
| 23–25/12 | 3 ngày dự phòng xử lý lỗi/việc trễ và nộp LMS; không thêm tính năng |
| ≤ 25/12 | Nộp LMS (báo cáo PDF, video, mã nguồn) — sớm hơn ngày thi ít nhất 2 ngày |

## 7. Quản lý Git

```text
main ─────────────────────────────●──────────────────────────●──▶   (chỉ nhóm trưởng merge)
  └─ phase1-core ──●──●──●──●──●──┘ (merge sau nghiệm thu 06/12)  │
       ↑ PR        p1/long/AS07-rrt-star, p1/khiem/AS01-kd-tree, …
                                    └─ phase2-extension ──●──●──┘ (merge 13/12)
                                         ↑ PR   p2/long/AS18-vamp-profiler, …
```

| Nhánh | Tạo từ | Ai tạo | Merge vào | Khi nào |
| :--- | :--- | :--- | :--- | :--- |
| `main` | — | — | — | Chỉ chứa bản đã qua cổng của từng phase |
| `phase1-core` | `main` (18/11) | Khiêm | `main` | Sau nghiệm thu Phần I (06/12), Khiêm merge |
| `p1/<thành-viên>/<mã>-<tên-ngắn>` (vd. `p1/long/AS07-rrt-star`) | `phase1-core` | Người làm task | `phase1-core` qua PR | Task đạt điều kiện hoàn thành |
| `phase2-extension` | `main` sau khi Phase 1 đã merge (07/12) | Khiêm | `main` | Phần mở rộng đạt yêu cầu (13/12), Khiêm merge |
| `p2/<thành-viên>/<mã>-<tên-ngắn>` (vd. `p2/long/AS18-vamp-profiler`) | `phase2-extension` | Người làm task | `phase2-extension` qua PR | Task đạt điều kiện hoàn thành |

* **Tên nhánh cá nhân**: `<phase>/<thành-viên>/<mã>-<tên-ngắn>`. Tên thành viên cố định: `khiem`, `vuong`, `long`, `bao`, `hoang`. Mã task `ASxx` giữ nguyên để đối chiếu tracking; phần tên ngắn viết chữ thường, không dấu, nối bằng `-`.
* **PR**: test xanh + ít nhất 1 thành viên khác review mới được merge vào nhánh phase. Không ai push thẳng vào `phase1-core`, `phase2-extension` hay `main`.
* **Giữ nhánh cập nhật**: trước khi tạo PR, cập nhật nhánh cá nhân từ nhánh phase (`git pull origin phase1-core` hoặc rebase) và tự xử lý conflict.
* **Sửa lỗi core trong Phase 2**: tạo nhánh `p2/<thành-viên>/<mã>-fix-<tên>` từ `phase2-extension`, PR vào `phase2-extension`; lỗi đi vào `main` khi Phase 2 được merge.
* **Nếu phần mở rộng NO-GO**: `phase2-extension` chỉ chứa các bản sửa core, vẫn merge vào `main` như bình thường.
* Commit bằng **tài khoản Git cá nhân** (rubric: *mọi thành viên có commit*; % đóng góp tính theo lịch sử commit).

## 8. Quy tắc khác

* Interface trong design (tên hàm, kiểu dữ liệu, định dạng CSV/scene) là hợp đồng chung; muốn đổi phải báo người liên quan.
* Cập nhật Status trong tracking khi bắt đầu/xong; trễ hạn ghi lý do vào Notes.
* Họp ngắn 2 lần/tuần: đã xong gì, kẹt gì, cần ai.
