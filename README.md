# Informed Motion Planning

Bài tập lớn môn **Giải thuật Nâng cao** — Đề tài 1: *Informed & Batch Sampling-based Planning*.

## Giới thiệu

**Bài toán:** tìm đường đi ngắn nhất từ điểm đầu đến điểm đích cho một robot trong không gian liên tục 2–4 chiều có vật cản hình hộp. Các thuật toán lấy mẫu ngẫu nhiên (*sampling-based*) như RRT\* luôn tìm được đường đi và cải thiện dần theo thời gian, nhưng hội tụ chậm vì lấy mẫu trên toàn bộ không gian.

**Ý tưởng chính:** **Informed RRT\*** chỉ lấy mẫu trong vùng hyperellipsoid có thể chứa đường đi tốt hơn đường hiện tại, nên hội tụ nhanh hơn RRT\* gốc.

## Mục tiêu

- Tự cài đặt bằng C++17: `kd-tree`, cây tìm đường, kiểm tra va chạm, **RRT\*** và **Informed RRT\***.
- So sánh với baseline **RRT-Connect của OMPL** trên cùng bài toán, cùng bộ kiểm tra va chạm và cùng ngân sách thời gian.
- Đánh giá bằng thực nghiệm lặp lại có seed cố định, trên ba lớp bài toán: nhiều vật cản (C1), hành lang hẹp (C2), số chiều cao 2D/3D/4D (C3).
- Các chỉ số: tỷ lệ thành công, thời gian tới lời giải đầu, độ dài đường đi, tốc độ hội tụ, số lần kiểm tra va chạm, bộ nhớ.
- Dùng Python để thống kê (Mann–Whitney U), vẽ đồ thị và tạo video mô phỏng; toàn bộ kết quả tái lập được bằng một quy trình tự động.
- *Mở rộng (tùy chọn):* tái hiện thực nghiệm **FCIT\*** trên robot Panda 7-DoF với VAMP, đo tỷ trọng thời gian kiểm tra va chạm.

## Luồng xử lý

`scene + cấu hình + seed` → `planner C++` → `CSV` → `phân tích Python` → `bảng, đồ thị, video`

## Bắt đầu

- Cài môi trường, build và chạy test: [docs/setup.md](docs/setup.md)
- Cấu trúc file, người phụ trách, quy tắc branch/PR: [CONTRIBUTING.md](CONTRIBUTING.md)

## Tài liệu

- [Đặc tả yêu cầu (SRS)](docs/requirements/SRS.md)
- [Thiết kế phần I — lõi bắt buộc](docs/specifications/design/2026-11-17-part1-core-design.md)
- [Thiết kế phần II — mở rộng FCIT\*/Panda/VAMP](docs/specifications/design/2026-11-17-part2-bonus-design.md)
- [Kế hoạch tổng thể](docs/specifications/plans/2026-11-18-master-plan.md)
- [Bài báo tham khảo](docs/papers_md/)

## Thành viên

| Thành viên | Kế hoạch |
| :--- | :--- |
| Khiêm (nhóm trưởng) | [plan-khiem](docs/specifications/plans/2026-11-18-plan-khiem.md) |
| Vương | [plan-vuong](docs/specifications/plans/2026-11-18-plan-vuong.md) |
| Long | [plan-long](docs/specifications/plans/2026-11-18-plan-long.md) |
| Bảo | [plan-bao](docs/specifications/plans/2026-11-18-plan-bao.md) |
| Hoàng | [plan-hoang](docs/specifications/plans/2026-11-18-plan-hoang.md) |

## Nhánh

- `main`: tài liệu và bản đã nghiệm thu.
- `phase1-core`: mã nguồn phần lõi; hướng dẫn build và đóng góp nằm ở `docs/setup.md` và `CONTRIBUTING.md` trên nhánh này.
