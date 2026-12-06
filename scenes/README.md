# Bộ scene benchmark AS04

Chạy `python3 scripts/gen_scenes.py` từ thư mục gốc để sinh lại bộ scene đã commit.
Dùng `--out-dir /tmp/imp-scenes` để sinh ra thư mục khác và so sánh.

| Lớp | Tinh chỉnh (`tune/`) | Đánh giá (`test/`) |
| --- | --- | --- |
| C1 — Nhiều vật cản 2D | 2 scene, 50 và 65 hộp | 3 scene, 45, 60 và 75 hộp |
| C2 — Hành lang hẹp 2D | Khe rộng 6, tâm ở y = 65 | Khe rộng 12, 6 và 2, tâm ở y = 70 |
| C3 — Nhiều chiều | 1 scene mỗi chiều 2D, 3D và 4D | 2 scene mỗi chiều 2D, 3D và 4D |

Ở C1 và C3, điểm đầu và đích cách nhau 70 đơn vị theo trục x, có
khoảng trống quanh mỗi điểm và một hộp chắn đường thẳng giữa chúng.
Mỗi scene C3 có 16 hộp rời nhau, chiếm đúng 16% không gian. Các hộp
được rải theo lưới 4×4 ở 2D, 4×2×2 ở 3D và 2×2×2×2 ở 4D.

Ở C2, tường chạm hai biên và chỉ chừa một khe lệch khỏi đường thẳng
từ điểm đầu đến đích.

Chọn tham số trên `tune/` rồi giữ nguyên khi chạy `test/`. Tên file trong
tập tinh chỉnh có hậu tố `_tune` để ID scene không trùng khi gộp kết quả.
