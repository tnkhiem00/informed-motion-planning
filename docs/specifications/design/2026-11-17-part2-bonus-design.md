# Thiết kế Phần II (Mở rộng, tuỳ chọn) — FCIT\* trên Panda 7-DoF bằng VAMP

* **Ngày**: 2026-11-17
* **Nguồn yêu cầu**: [`docs/requirements/SRS.md`](../../requirements/SRS.md) FR-8 (gọi tắt "SRS").
* **Phụ thuộc**: spec Phần I [`2026-11-17-part1-core-design.md`](2026-11-17-part1-core-design.md). Phần II dùng lại header CSV, quy ước 1 process/run, `run_experiments.py` và `analysis/` của Phần I.
* **Điều kiện bắt đầu**: Phần I đã **nghiệm thu ngày 06/12**, gồm core, toàn bộ thí nghiệm, phân tích, profiling và tái lập (§I.9 của spec Phần I). Phần II thực hiện trong Phase 2, **07–13/12**; đây là phần **tuỳ chọn** (+1.0 điểm). Bỏ giữa chừng không được làm hỏng Phần I.

---

## 0. Mục đích, mục tiêu, phạm vi

**Vì sao làm**: lấy tối đa +1.0 điểm thưởng với chi phí thấp, sau khi phần bắt buộc đã chắc chắn.

**Mục tiêu (FR-8)**
* Chạy FCIT\* trên Panda 7-DoF với các môi trường MotionBenchMaker do VAMP cung cấp: `table_pick`, `bookshelf_small`, `cage` (3 môi trường paper FCIT\* dùng cho hình).
* So sánh với các planner có sẵn trong VAMP, cùng ngân sách.
* Đo **tỷ trọng thời gian collision checking** trên tổng thời gian lập kế hoạch (FR-8.2).

**Không làm**
* Tự cài lại FCIT\*, EIT\* hoặc collision checker cho Panda.
* Dựng MotionBenchMaker gốc (ROS/MoveIt).
* Đường cong hội tụ (cost theo thời gian) của FCIT\*. Chỉ đo lời giải đầu tiên, giống Tbl. I của paper.

**Anti-goals**
* Code Phần II làm hỏng build/test của Phần I (khi `BUILD_BONUS=OFF`).
* Báo cáo `cc_fraction` mà không nêu overhead của chính bộ đo.
* Không tách bạch phần lấy từ VAMP và phần nhóm tự viết.

**Cách hiểu "tái hiện"**: đề bài chỉ ghi *"Tái hiện EIT\* hoặc FCIT\* trên MotionBenchMaker (Panda 7-DoF); đo tỷ trọng thời gian collision checking"*, và liệt kê `github.com/KavrakiLab/vamp` là mã nguồn tham chiếu. Ràng buộc "tự cài" của SRS §2.2 chỉ áp cho phần lõi. Vì vậy spec hiểu "tái hiện" là **tái hiện thực nghiệm**: chạy lại FCIT\* trên benchmark, đối chiếu xu hướng với Tbl. I của paper, và tự viết phần đo collision checking. Đây **không** phải tự cài lại FCIT\*. Báo cáo phải ghi rõ cách hiểu này. Nên hỏi lại giảng viên một câu trước khi bắt đầu.

---

## Approaches (đã chốt cùng người dùng)

1. **FCIT\* trên VAMP** *(chọn)*: FCIT\* được thiết kế cho VAMP; VAMP có sẵn mô hình Panda và 100 bài toán sinh sẵn cho mỗi môi trường MotionBenchMaker; không cần ROS.
2. **EIT\* qua OMPL + MotionBenchMaker**: MotionBenchMaker gốc phụ thuộc ROS/MoveIt; setup trên WSL nặng và dễ vỡ. Loại.

---

## II.1. Những gì đã biết về VAMP (đọc repo `KavrakiLab/vamp` nhánh `main`, 2026-11-17)

* **Planner**: `rrtc`, `prm`, `fcit`, `aorrtc` (`src/impl/vamp/planning/*.hh`). **FCIT\* có sẵn.** AORRTC là planner ASAO thứ hai. Không có RRT\* hay BIT\*; `grrtstar.hh` có trong repo nhưng README không nhắc tới, nên không dùng.
* **Tập so sánh**: `vamp_fcit`, `vamp_aorrtc`, `vamp_rrtc`.
* **Bài toán**: `resources/panda/problems.tar.bz2`, chuyển đổi bằng `resources/problem_tar_to_pkl_json.py --robot panda`. Có 7 môi trường × 100 bài.
* **Kiểm tra va chạm**: `validate_motion` → `validate_vector` → `Robot::fkcc` (`validate.hh`). VAMP **không** có bộ đo thời gian cho từng lần kiểm tra. Đây chính là phần nhóm tự viết.
* **Kết quả**: `PlanningResult{ path, cost, nanoseconds, iterations, size }`.
* **Phần cứng**: x86 cần AVX2 và BMI2.

## II.2. Bước 0 — spike kiểm chứng (07–08/12, go/no-go)

Cần chốt:
* (a) Build được VAMP trên máy nhóm, và chạy được `evaluate_mbm.py --planner fcit` trên `table_pick`.
* (b) Hàm va chạm mà **cả ba** planner cùng đi qua. Đây là chỗ đặt bộ đo.
* (c) Định dạng bài toán sau chuyển đổi.
* (d) Settings và điều kiện dừng của FCIT\*/AORRTC.

Kết quả GO/NO-GO ghi vào `bonus/SPIKE.md` chậm nhất 08/12. Nếu GO: bài toán Panda bàn giao 09/12, tích hợp VAMP và bộ đo xong 10/12, chạy đủ thí nghiệm + đo overhead xong 12/12, chốt phân tích và nghiệm thu phần mở rộng 13/12.

* **Đạt** → làm tiếp II.3.
* **Không build được hoặc CPU không hỗ trợ** → dừng Phần II, ghi lý do vào mục *Extensions* của báo cáo.
* Không tự cài FCIT\* từ đầu trong bất kỳ trường hợp nào: khối lượng gần bằng Phần I, không đáng với +1.0.

## II.3. Thiết kế

* **Cách ly**: mọi thứ nằm trong `bonus/`, build bằng `-DBUILD_BONUS=ON` (mặc định OFF). `reproduce_all.sh` có cờ `--bonus` riêng. Thay đổi duy nhất được phép trong Phần I: thêm `--experiments` và `--timeout-s` cho `run_experiments.py`.
* **VAMP**: kéo về bằng `FetchContent`, **ghim theo commit SHA**. Patch của nhóm nằm ở `bonus/patches/`.
* **Profiler**: patch bọc điểm va chạm chung bằng `std::chrono::steady_clock`, cộng dồn số lần gọi và nanosecond vào bộ đếm `thread_local`. Bật bằng macro `VAMP_CC_PROFILE`.
  * Build hai bản: có đo và không đo.
  * So median thời gian giữa hai bản để ra **overhead**.
  * Nếu overhead > 10% thì hiệu chỉnh `cc_fraction` bằng chi phí một lần gọi đồng hồ, đo riêng.
* **Bài toán**: `bonus/convert_problems.py` (dùng package Python `vamp`) chuyển 5 bài đầu (idx 0–4) của mỗi môi trường sang file text `.prob`, tương tự `.scene` của Phần I. Các file này được commit.
  * Có test đối chiếu C++ và Python: tính hợp lệ của start, goal và đường thẳng start→goal phải khớp 100%, để bắt lỗi lệch trục hoặc quaternion.
* **Harness**: `imp_bonus_bench`, 1 process/run.
  * File CSV: một dòng mỗi run, header giống Phần I với `dim = 7`; `best_cost` = độ dài L2 của **lời giải đầu tiên**; `clearance`/`smoothness` để trống; `collision_checks` = số lần gọi đếm được.
  * File `profile.csv` có các cột `planner,problem_id,seed,total_ms,cc_ms,cc_calls,cc_fraction`.
* **Ngân sách và công bằng**:
  * Cùng `max_iterations` cho mọi planner.
  * Timeout cứng bên ngoài: 10 s cho `table_pick`, 100 s cho `bookshelf_small` và `cage` (§IV paper FCIT\*). Hết giờ được tính là thất bại.
  * Tắt path simplification. FCIT\* tắt `optimize`.
* **Số lần chạy**: 3 môi trường × 5 bài × 3 planner × 50 seed = 2.250 run (NFR-2).
* **Phân tích**: `analysis/bonus.py`, dùng lại các hàm thống kê của Phần I.
  * Bảng theo bố cục Tbl. I của paper: success %, median thời gian, median cost, theo planner × môi trường.
  * Mann–Whitney giữa FCIT\* và từng planner.
  * Biểu đồ cột `cc_fraction` (median + IQR).
  * CDF tỉ lệ bài giải được theo thời gian.

## II.4. Definition of Done

* `reproduce_all.sh --bonus` chạy lại được trên bản clone mới.
* Có bảng cost/thời gian/success + p-value, biểu đồ `cc_fraction` kèm overhead đã đo, và nhận xét đối chiếu với Tbl. I của paper (lệch được phép nhưng phải giải thích).
* Ngày 13/12 bàn giao ghi chú nguồn (VAMP/nhóm tự viết), nhận xét, bảng/hình và số đo overhead cho Phase 3. README có yêu cầu CPU và VAMP commit. Mục *Extensions* hoàn chỉnh trong báo cáo theo lịch Phase 3 (nháp 18/12, final 22/12).

## Để lại cho người xây dựng

* Vị trí chính xác của patch (chốt ở spike).
* Định dạng chi tiết các dòng vật cản trong `.prob`.
* Giá trị `max_iterations` (mặc định VAMP, ghi vào `.meta`).
