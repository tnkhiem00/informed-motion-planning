# Kế hoạch tổng thể — BTL Đề tài 1: Informed & Batch Sampling-based Planning

* **Thời gian**: 18/11/2026 → 22/12/2026 (3 giai đoạn) · 23/12 – 25/12 dự phòng · **nộp LMS chậm nhất 25/12/2026**.
* **Nhóm**: Khiêm (trưởng nhóm), Vương, Long, Bảo, Hoàng.
* **Tài liệu thiết kế**: [Phần I — Bắt buộc](../design/2026-11-17-part1-core-design.md) · [Phần II — Mở rộng](../design/2026-11-17-part2-bonus-design.md) · [SRS](../../requirements/SRS.md).
* **Kế hoạch cá nhân**: [Khiêm](2026-11-18-plan-khiem.md) · [Vương](2026-11-18-plan-vuong.md) · [Long](2026-11-18-plan-long.md) · [Bảo](2026-11-18-plan-bao.md) · [Hoàng](2026-11-18-plan-hoang.md).
* **Trạng thái công việc**: xem [hướng dẫn theo dõi](#tracking); mã `ASxx` dùng chung giữa plan, PR và bảng tracking.

**Cách đọc**: xem lộ trình và mốc chung ở mục 1, 6; mở kế hoạch cá nhân để xem việc cần làm, cách bắt đầu và điều kiện hoàn thành. Quy trình PR ở mục 7.

<a id="lam-doc-lap"></a>

## Làm độc lập

Mỗi người có thể bắt đầu phần mình theo interface đã thống nhất, rồi ghép module qua PR.

1. **Code theo tài liệu thiết kế.** Dùng tên file (§I.2), interface (§I.4) và định dạng scene/CSV/dump cây (§I.3, §I.5) của Phần I. AS01 của Vương là **PR đầu tiên, merge vào `phase1-core` ngày 19/11**, gồm CMake, GoogleTest, `types.hpp` và đọc scene. Khung build tự nhận `tests/test_*.cpp`. Nếu khung trễ, vẫn viết header/test theo interface và build trực tiếp bằng `g++`.
2. **Dùng bản tạm để bắt đầu sớm.** Module chưa có thì viết bản tối giản cùng interface, hoặc dùng dữ liệu giả đúng định dạng để kiểm thử. Bản tạm chỉ dùng để phát triển và test riêng; không đưa bản tạm của module khác vào PR. Khi ghép module thật hoặc xử lý conflict, giữ bản của chủ module.
3. **Phân biệt kiểm thử riêng và hoàn thành task.** Đạt trên bản tạm là tiến độ kiểm thử riêng. Chỉ đánh dấu hoàn thành khi đạt toàn bộ điều kiện trong task, kể cả chạy trên dữ liệu/module thật nếu task yêu cầu. Thiếu đầu vào thì ghi rõ đầu vào còn thiếu, người phụ trách và mốc cần nhận trong tracking.
4. **Ghép chạy thật tại mốc chung** (mục 6). Chủ module sửa lỗi phần mình. AS14 (tinh chỉnh), AS13 (chạy thí nghiệm), AS15 (profiling/nghiệm thu), AS11 (phân tích dữ liệu thật) và các task mở rộng cần đầu vào tích hợp; người làm chuẩn bị script/test trước và chạy lại khi đầu vào sẵn sàng.
5. **Có thể chuẩn bị tài liệu sớm.** AS17, AS18 và nội dung báo cáo AS21–AS25 có thể bắt đầu trước lịch chính; hình/bảng thật cập nhật sau. Mỗi người viết ở `report/sections/<tên>.tex`. Trong giai đoạn 2, AS19 và AS20 có thể bắt đầu theo lịch task trước kết luận GO ngày 08/12. Ai còn việc core chưa xong thì ưu tiên core; nhánh mở rộng chỉ tạo sau khi core đã nghiệm thu và merge (mục 7).
6. **GO/NO-GO quyết định làm tiếp phần mở rộng.** GO: tiếp tục triển khai và thí nghiệm. NO-GO: dừng AS16, AS19, AS20, ghi kết luận và lý do vào `bonus/SPIKE.md` cùng tracking; báo cáo chỉ nêu lý do dừng, không trình bày như kết quả mở rộng đã hoàn thành.

## 1. Lộ trình

| Giai đoạn | Thời gian | Trọng tâm |
| :--- | :---: | :--- |
| **1 — Hoàn tất core & thực nghiệm** | 18/11 – 06/12 (19 ngày) | Hoàn tất code, kiểm thử, tinh chỉnh, toàn bộ thí nghiệm và ablation, thống kê, animation, profiling và kiểm tra tái lập; nghiệm thu core ngày 06/12 |
| **2 — Mở rộng + chuẩn bị tài liệu** | 07/12 – 13/12 (1 tuần) | Long, Bảo, Hoàng làm FCIT\*/VAMP theo quy tắc bắt đầu và GO/NO-GO ở trên; Khiêm lập dàn ý báo cáo; Vương làm mẫu slide + kịch bản video |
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

## 3. Giai đoạn 1 — Hoàn tất core & thực nghiệm (18/11 – 06/12)

Giai đoạn 1 bàn giao trọn phần core: code, kiểm thử, tinh chỉnh tham số, thí nghiệm chính + ablation, dữ liệu, bảng/hình, animation, profiling và tái lập trên máy khác. Báo cáo có thể chuẩn bị sớm; hạn bàn giao thuộc giai đoạn 3.

Các mốc chốt tham số, chạy thử, chạy đầy đủ và nghiệm thu nằm ở mục 6. Profiling chạy trên máy riêng hoặc khác thời điểm benchmark để tránh ảnh hưởng phép đo.

### Phân công theo thành viên

| Người | Việc | Mã |
| :--- | :--- | :---: |
| **Khiêm** | kd-tree; Cây tìm đường; Profiling core & kiểm tra tái lập, nghiệm thu Phần I | AS03, AS10, AS15 |
| **Vương** | Khung dự án & đọc bài toán; Bộ lấy mẫu đều & lấy mẫu informed; Animation cây mở rộng & elip informed | AS01, AS08, AS12 |
| **Long** | RRT* & Informed RRT*; Tinh chỉnh tham số | AS06, AS14 |
| **Bảo** | Bộ kiểm tra va chạm; Chương trình chạy thí nghiệm & CSV; Baseline OMPL RRT-Connect; Chạy hàng loạt, tái lập 1 lệnh, README, chạy thí nghiệm | AS02, AS05, AS09, AS13 |
| **Hoàng** | Bộ bài toán 3 lớp; Công cụ tính c* tối ưu (2D); Thống kê & đồ thị | AS04, AS07, AS11 |

### Thứ tự thực hiện & phụ thuộc (Phase 1)

| Mã | Việc | Phụ trách | Thời gian | Phụ thuộc |
| :---: | :--- | :---: | :---: | :--- |
| AS01 | Khung dự án & đọc bài toán | Vương | 18/11 – 19/11 | — |
| AS02 | Bộ kiểm tra va chạm | Bảo | 20/11 – 23/11 | AS01 |
| AS03 | kd-tree | Khiêm | 20/11 – 23/11 | AS01 |
| AS08 | Bộ lấy mẫu đều & lấy mẫu informed | Vương | 20/11 – 23/11 | AS01 |
| AS10 | Cây tìm đường | Khiêm | 20/11 – 22/11 | AS01 |
| AS07 | Công cụ tính c* tối ưu (2D) | Hoàng | 23/11 – 25/11 | AS02 |
| AS05 | Chương trình chạy thí nghiệm & CSV | Bảo | 27/11 – 29/11 | AS01, AS02 |
| AS04 | Bộ bài toán 3 lớp | Hoàng | 25/11 – 26/11 | AS07 |
| AS06 | RRT* & Informed RRT* | Long | 29/11 – 01/12 | AS02, AS03, AS05, AS08, AS10 |
| AS09 | Baseline OMPL RRT-Connect | Bảo | 29/11 – 01/12 | AS02, AS05 |
| AS14 | Tinh chỉnh tham số | Long | 01/12 – 02/12 | AS04, AS05, AS06 |
| AS12 | Animation cây mở rộng & elip informed | Vương | 01/12 – 03/12 | AS04, AS05, AS06 |
| AS13 | Chạy hàng loạt, tái lập 1 lệnh, README, chạy thí nghiệm | Bảo | 02/12 – 04/12 | AS04, AS05, AS06, AS09, AS14 |
| AS11 | Thống kê & đồ thị | Hoàng | 04/12 – 05/12 | AS07, AS13 |
| AS15 | Profiling core & kiểm tra tái lập, nghiệm thu Phần I | Khiêm | 04/12 – 06/12 | AS11, AS12, AS13 |

## 4. Giai đoạn 2 — Mở rộng + chuẩn bị tài liệu (07/12 – 13/12)

Áp dụng quy tắc *Làm độc lập*: có thể chuẩn bị trước, ưu tiên việc core còn trễ và chỉ tạo nhánh mở rộng sau khi core đã nghiệm thu/merge. Nếu core chưa đạt ngày 06/12, Khiêm ghi nhận việc trễ và chốt kế hoạch khắc phục cùng người phụ trách. Các task Giai đoạn 2 giới hạn tối đa 3 ngày (task nhẹ 2 ngày):

* **07–08/12**: hoàn tất dàn ý báo cáo (AS17), mẫu slide & kịch bản video (AS18); đồng thời chốt mốc GO/NO-GO VAMP (08/12). NO-GO thì dừng phần mở rộng và ghi lý do; giữ lịch báo cáo, video.
* **08–10/12**: hoàn tất tích hợp VAMP và bộ đo (AS19, không chờ GO; Hoàng bàn giao bài toán Panda 09/12).
* **10–12/12**: chạy xong thí nghiệm mở rộng Panda và đo overhead (AS16).
* **12–13/12**: phân tích, nghiệm thu kết quả mở rộng nếu GO (AS20).

| Mã | Việc | Phụ trách | Thời gian | Phụ thuộc |
| :---: | :--- | :---: | :---: | :--- |
| AS17 | Dàn ý báo cáo | Khiêm | 07/12 – 08/12 | — |
| AS18 | Mẫu slide & kịch bản video | Vương | 07/12 – 08/12 | AS12 |
| AS19 | Mở rộng: tích hợp VAMP & bộ đo va chạm | Long | 08/12 – 10/12 | AS15 |
| AS16 | Mở rộng: kiểm tra khả thi VAMP & chạy thí nghiệm Panda | Bảo | 10/12 – 12/12 | AS19 |
| AS20 | Mở rộng: bài toán Panda & phân tích | Hoàng | 12/12 – 13/12 | AS16 |

## 5. Giai đoạn 3 — Báo cáo, slide, quay video (14/12 – 22/12)

Mỗi người viết mục báo cáo + slide + trình bày theo chủ đề ở mục 2, bám dàn ý và kịch bản từ Giai đoạn 2. Hạn chung: bản nháp đủ 9 phần và slide ngày **18/12**, quay chung **19/12**, hoàn tất bản cuối **22/12**.

| Mã | Việc | Phụ trách | Thời gian | Phụ thuộc |
| :---: | :--- | :---: | :---: | :--- |
| AS21 | Báo cáo + slide + trình bày: Bài toán, cấu trúc dữ liệu & độ phức tạp | Khiêm | 14/12 – 22/12 | AS15, AS17, AS18 |
| AS22 | Báo cáo + slide + trình bày: Informed sampling | Vương | 14/12 – 22/12 | AS08, AS12, AS17, AS18 |
| AS23 | Báo cáo + slide + trình bày: RRT* & Informed RRT* | Long | 14/12 – 22/12 | AS06, AS14, AS17, AS18 |
| AS24 | Báo cáo + slide + trình bày: Thiết kế thực nghiệm, baseline & phần mở rộng | Bảo | 14/12 – 22/12 | AS13, AS16, AS17, AS18 |
| AS25 | Báo cáo + slide + trình bày: Kết quả & thống kê | Hoàng | 14/12 – 22/12 | AS11, AS17, AS18, AS20 |

## 6. Mốc kiểm tra và bàn giao

Người điều phối theo dõi đầu vào và xác nhận đầu ra tại mỗi mốc; người phụ trách task vẫn thực hiện và sửa lỗi phần mình. Các việc ghép báo cáo, điều phối quay, dựng video và nộp bài chưa chốt người thực hiện: **Khiêm chốt phân công chậm nhất 13/12** và cập nhật bảng dưới.

| Ngày | Đầu ra cần có | Người điều phối / phụ trách |
| :---: | :--- | :--- |
| 19/11 | Khung build AS01 đã merge vào `phase1-core` | Vương; Khiêm merge |
| 29/11 | Khung chạy thí nghiệm & CSV (AS05) sẵn sàng cho tích hợp planner | Bảo |
| 01/12 | Ghép module thật: `imp_bench` chạy đủ 3 planner (AS06, AS09) trên scene thật | Khiêm điều phối; Long, Bảo tích hợp |
| 02/12 | Chốt tham số trên tập tinh chỉnh (AS14), lưu cấu hình và bảng giá trị đã thử; bắt đầu chạy thí nghiệm chính (AS13) | Long (AS14); Bảo (AS13) |
| 03/12 | Có animation C1/C2 từ dump thật (AS12) | Vương |
| 04/12 | Đủ thí nghiệm core + ablation (AS13); bắt đầu phân tích (AS11) và profiling C1/C2/C3 (AS15) | Bảo (thí nghiệm), Khiêm (profiling) |
| 05/12 | Chốt bảng/hình, p-value, optimality gap (AS11); kiểm tra đủ animation | Hoàng (bảng/hình), Vương (animation) |
| 06/12 | Nghiệm thu Phần I theo thiết kế §I.9; tái lập đầy đủ trên máy thành viên khác (AS15) | Khiêm; thành viên không viết pipeline chạy tái lập |
| 08/12 | Có dàn ý/khung báo cáo (AS17), mẫu slide & kịch bản (AS18); kết luận GO/NO-GO VAMP kèm lý do trong `bonus/SPIKE.md` | Khiêm (AS17), Vương (AS18), Bảo (GO/NO-GO) |
| 09/12 | Bài toán Panda đã chuyển đổi và đối chiếu C++/Python (nếu GO) | Hoàng |
| 10/12 | Hoàn tất tích hợp VAMP và bộ đo (AS19, nếu GO) | Long |
| 12/12 | Đủ thí nghiệm mở rộng và số đo overhead (AS16, nếu GO) | Bảo |
| 13/12 | Nghiệm thu mở rộng & phân tích Panda (AS20, nếu GO); chốt người làm các việc chung | Khiêm điều phối; Hoàng (AS20) |
| 18/12 | Bản nháp báo cáo đủ 9 phần + slide đầy đủ | Người ghép: chốt trước hoặc trong 13/12 |
| 19/12 | Quay video chung cả nhóm | Người điều phối buổi quay: chốt trước hoặc trong 13/12 |
| 22/12 | Video dựng xong và đăng công khai; báo cáo bản cuối; tag repo | Người ghép/dựng: chốt trước hoặc trong 13/12; Khiêm tag repo |
| 23–25/12 | Xử lý lỗi/việc trễ và nộp LMS; không thêm tính năng | Chủ task; Khiêm điều phối |
| ≤ 25/12 | Nộp LMS đủ báo cáo PDF, video, mã nguồn; sớm hơn ngày thi ít nhất 2 ngày | Người nộp: chốt trước hoặc trong 13/12 |

## 7. Quản lý Git

```text
main ─────────────────────────────●──────────────────────────●──▶   (chỉ nhóm trưởng merge)
  └─ phase1-core ──●──●──●──●──●──┘ (merge sau nghiệm thu 06/12)  │
       ↑ PR        p1/long/AS06-rrt-star, p1/khiem/AS03-kd-tree, …
                                    └─ phase2-extension ──●──●──┘ (merge 13/12)
                                         ↑ PR   p2/long/AS19-vamp-profiler, …
```

| Nhánh | Tạo từ | Ai tạo | Merge vào | Khi nào |
| :--- | :--- | :--- | :--- | :--- |
| `main` | — | — | — | Chỉ chứa bản đã nghiệm thu của từng giai đoạn |
| `phase1-core` | `main` (18/11) | Khiêm | `main` | Sau nghiệm thu Phần I (06/12), Khiêm merge |
| `p1/<thành-viên>/<mã>-<tên-ngắn>` (vd. `p1/long/AS06-rrt-star`) | `phase1-core` | Người làm task | `phase1-core` qua PR | Task đạt điều kiện hoàn thành |
| `phase2-extension` | `main` sau khi Giai đoạn 1 đã merge (07/12) | Khiêm | `main` | Phần mở rộng đạt yêu cầu (13/12), Khiêm merge |
| `p2/<thành-viên>/<mã>-<tên-ngắn>` (vd. `p2/long/AS19-vamp-profiler`) | `phase2-extension` | Người làm task | `phase2-extension` qua PR | Task đạt điều kiện hoàn thành |

* **Tên nhánh cá nhân**: `<phase>/<thành-viên>/<mã>-<tên-ngắn>`, trong đó `phase` là `p1` hoặc `p2`. Tên thành viên cố định: `khiem`, `vuong`, `long`, `bao`, `hoang`. Mã task `ASxx` giữ nguyên để đối chiếu tracking; phần tên ngắn viết chữ thường, không dấu, nối bằng `-`.
* **PR**: test xanh + ít nhất 1 thành viên khác review mới được merge vào nhánh giai đoạn. Không ai push thẳng vào `phase1-core`, `phase2-extension` hay `main`.
* **Giữ nhánh cập nhật**: trước khi tạo PR, cập nhật nhánh cá nhân từ nhánh giai đoạn (`git pull origin phase1-core` hoặc rebase) và tự xử lý conflict. PR sau xử lý conflict; file của module khác thì giữ bản của chủ module. File dùng chung (`CMakeLists.txt`, `types.hpp`, `README.md`): chỉ thêm phần mình, không sửa phần người khác.
* **Sửa lỗi core trong Giai đoạn 2**: tạo nhánh `p2/<thành-viên>/<mã>-fix-<tên>` từ `phase2-extension`, PR vào `phase2-extension`; lỗi đi vào `main` khi Giai đoạn 2 được merge.
* **Nếu phần mở rộng NO-GO**: `phase2-extension` chỉ chứa các bản sửa core, vẫn merge vào `main` như bình thường.
* Commit bằng **tài khoản Git cá nhân** (rubric: *mọi thành viên có commit*; % đóng góp tính theo lịch sử commit).

<a id="tracking"></a>

## 8. Theo dõi tiến độ

* **Bảng tracking**: `Tracking_task.xlsm` ở thư mục gốc repo (xếp theo Phase 1, 2, 3 và thứ tự phụ thuộc). Khi cập nhật tiến độ, đồng bộ mã `ASxx` giữa PR và bảng tracking.
* **Khi bắt đầu/xong**: cập nhật Status; khi xong kèm link PR và đầu ra hoặc lệnh kiểm tra. Kiểm thử đạt với bản tạm chưa thay thế điều kiện hoàn thành cần dữ liệu/module thật.
* **Khi thiếu đầu vào hoặc trễ hạn**: ghi vào Notes: còn thiếu gì, cần ai, mốc cần nhận và ảnh hưởng tới mốc chung; báo người điều phối mốc đó.
* **Task mở rộng khi NO-GO**: ghi “Dừng do NO-GO” cùng lý do và link `bonus/SPIKE.md`; không đánh dấu như đã chạy đủ thí nghiệm.

## 9. Quy tắc phối hợp

* Interface trong tài liệu thiết kế (tên hàm, kiểu dữ liệu, định dạng CSV/scene) là hợp đồng chung; muốn đổi phải báo người liên quan.
* Họp ngắn 2 lần/tuần: đã xong gì, kẹt gì, cần ai.
