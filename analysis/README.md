# Phân tích AS11

Từ gốc repo, chạy sau khi đã khôi phục dữ liệu AS13 theo checksum trong
`results/datasets/SHA256SUMS` và bảng chi phí tham chiếu AS07.

```bash
python3 analysis/run_analysis.py
```

Lệnh mặc định đọc `results/raw/as13_manifest.json`, các cặp CSV/meta trong
manifest và `results/optimal.csv`. Workflow `scripts/reproduce_all.sh --full`
gọi cùng entry point với dữ liệu raw chỉ đọc. Với pilot, dùng
`--raw <pilot>/raw --optimal <pilot>/optimal.csv --output <pilot>` để lưu
kết quả vào thư mục riêng.

- `tables/as11_summary.csv` và `.tex` chứa tỉ lệ thành công, CI 95%
  Clopper–Pearson, trung vị và tứ phân vị của cost và thời gian tới lời giải
  đầu, cùng trung bình/CI 95% Student t trên các cost hữu hạn của run thành công.
- `tables/as11_mann_whitney.csv` và `.tex` chứa U và p-value hai phía
  cho các cặp planner main và các cặp biến thể ablation trong cùng scene.
  Run độc lập, không ghép cặp theo seed. P-value chưa hiệu chỉnh so sánh bội.
- `tables/as11_runs.csv` lưu kết quả tại budget và số đo tài nguyên ở
  thời điểm hoàn tất thực tế. `tables/as11_time_series.csv` chứa 101 mốc
  từ 0 đến budget. `tables/as11_optimality_gap.csv` và `.tex` lấy gap
  cuối từ các scene 2D có chi phí tham chiếu hữu hạn và dương.
- `figures/` chứa PDF cost–time, success–time, gap, ablation và log–log.
  Hình log–log dùng chênh lệch thời gian chia cho chênh lệch số vòng lặp
  giữa hai dòng đo RRT* liên tiếp. Các điểm là trung vị theo bin cỡ cây và
  số chiều. Đường log(n) được đổi tỷ lệ theo dữ liệu đo.
- `planner_arena.db` chứa thí nghiệm theo scene, planner và biến thể,
  số đo cuối và chuỗi tiến độ theo schema SQLite OMPL, với thời gian
  tính bằng giây và bộ nhớ tính bằng MiB.

Success dùng thời điểm lời giải exact đầu tiên trong `.meta`. Với RRT*,
cost lấy từ mốc cuối tại hoặc trước thời điểm truy vấn. OMPL dùng cost
của đường cố định kể từ thời điểm có lời giải exact. Run chưa có lời giải
trong budget nhận `inf` khi xếp hạng. Trung vị và tứ phân vị giữ nguyên
`inf`; trên PDF, đoạn có trung vị hoặc cận dải vô hạn được bỏ trống.
CI của trung bình để trống khi có ít hơn hai cost hữu hạn.

```bash
python3 -m unittest discover -s analysis/tests -p test_as11.py
```
