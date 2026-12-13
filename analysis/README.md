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
  Bảng cũng có trung vị và tứ phân vị của clearance, smoothness, bộ nhớ đỉnh,
  số lần kiểm tra va chạm và số node.
- `tables/as11_mann_whitney.csv` và `.tex` chứa U và p-value hai phía
  cho các cặp planner main và các cặp biến thể ablation trong cùng scene.
  Run độc lập, không ghép cặp theo seed. P-value chưa hiệu chỉnh so sánh bội.
  Cột `n_a` và `n_b` đếm các run có giá trị dùng trong từng phép kiểm định.
- `tables/as11_runs.csv` lưu cost, clearance và smoothness của đường tại budget, cùng số đo tài nguyên ở
  thời điểm hoàn tất thực tế. `tables/as11_time_series.csv` chứa 101 mốc
  từ 0 đến budget. `tables/as11_optimality_gap.csv` và `.tex` lấy gap
  cuối từ các scene 2D có chi phí tham chiếu hữu hạn và dương.
- `figures/` chứa PDF cost–time, success–time, gap, ablation và log–log.
  Hình log–log dùng chênh lệch thời gian chia cho chênh lệch số vòng lặp
  giữa hai dòng đo RRT* liên tiếp. Mỗi lớp scene có một panel, gồm các
  đường trung vị theo bin cỡ cây cho từng scene và planner. Đường log(n)
  được đổi tỷ lệ theo dữ liệu đo. Hình success–time dùng đúng thời điểm
  lời giải đầu và phóng to đến sau lời giải cuối khi cả nhóm thành công.
  Hình ablation có thêm relative gap trên trục log đối xứng.
- `planner_arena.db` chứa thí nghiệm theo scene, planner và biến thể,
  số đo cuối và chuỗi tiến độ theo schema SQLite OMPL, với thời gian
  tính bằng giây và bộ nhớ tính bằng MiB.

Success dùng thời điểm lời giải exact đầu tiên trong `.meta`. Với RRT*,
timestamp quan sát được đưa về mốc log hoặc budget khi vượt mốc tối đa
0,05 ms và tối đa 1% interval. Thời gian lời giải đầu và thời gian hoàn tất
thực tế vẫn giữ nguyên. Cost, clearance và smoothness lấy từ quan sát mới
nhất đủ điều kiện tại mốc truy vấn. OMPL dùng các số đo của đường cố định
kể từ thời điểm có lời giải exact.

Run chưa có lời giải trong budget nhận `inf` khi xếp hạng. Nếu thời điểm
lời giải đã được ghi nhưng chưa có quan sát cost hợp lệ, cost để trống
và được loại khỏi thống kê cost, gap và kiểm định cost. Các run đó vẫn
được tính trong tỉ lệ thành công và kiểm định thời gian lời giải đầu.
Trung vị và tứ phân vị giữ nguyên `inf`. PDF để trống đoạn có trung vị
hoặc cận dải vô hạn hay thiếu dữ liệu. CI của trung bình để trống khi
có ít hơn hai cost hữu hạn.

```bash
python3 -m unittest discover -s analysis/tests -p test_as11.py
```

## Phân tích Panda AS20

Dùng thư mục `full/` và thư mục overhead cùng revision theo hướng dẫn AS16
trong [bonus/README.md](../bonus/README.md). Chạy từ gốc repo.

```bash
python3 analysis/bonus.py --runs build-panda-results/full \
  --overhead build-panda-results/overhead.TEN_PHIEN --out build-panda-analysis
```

Bảng tổng hợp trình bày tỉ lệ thành công, trung vị thời gian và độ dài
của lời giải đầu tiên theo môi trường và planner. Run unsolved và timeout
nhận `inf` khi tính trung vị và Mann–Whitney. Kiểm định hai phía so FCIT*
với từng baseline trên từng bài, dùng Holm cho toàn bộ họ kiểm định.
CDF chia cho toàn bộ số run, kể cả timeout. File `panda_success_cdf.csv`
lưu tỉ lệ tích lũy tại từng mốc có lời giải để tái tạo đường trong PDF.

Tỷ trọng collision checking dùng thời gian của toàn bộ lần chạy đã hoàn
tất, gồm cả tối ưu của AORRTC. Timeout chỉ có trạng thái nên vắng mặt ở
thống kê này. Overhead là tỉ số trung vị ON/OFF trên các cặp cùng kết quả,
chia theo planner, môi trường và trạng thái solved hay unsolved.

Khi overhead vượt 10%, đo median chi phí gọi đồng hồ trên cùng máy sau
benchmark bằng `c++ -O3 -std=c++17 analysis/bonus_clock.cpp -o /tmp/bonus_clock`
và truyền kết quả `/tmp/bonus_clock` qua `--clock-ns`. Ước lượng trừ một
lần gọi khỏi thời gian collision checking và hai lần khỏi tổng thời gian
cho mỗi lần đếm FK+CC. Cả tỷ trọng đo trực tiếp và giá trị dùng sau hiệu
chỉnh đều có trong bảng CSV. Khi thiếu `--clock-ns`, mọi cột hiệu chỉnh
của một ô môi trường–planner để trống nếu ô đó có lượt cần hiệu chỉnh.
Hình khi đó dùng số đo trực tiếp. Lượt thuộc trạng thái chưa có cặp
overhead giữ tỷ trọng thô khi gộp vào ô. Tổng thời gian sau hiệu chỉnh
không dương sẽ báo lỗi.
