# AS20 · Kết quả Panda 7-DoF

Chạy bằng AS16 trên commit `f952681f73d58b9e55e8110d7dcfd5662eee3936`,
VAMP v0.6.4, Release, AMD EPYC 9375F, Ubuntu 24.04.2 và GCC 13.3.
Mỗi ô gộp 5 bài × 50 seed, với giới hạn 5.000 iteration và 100.000 sample.
Hạn ngoài là 10 s ở table pick và 100 s ở hai môi trường còn lại.
Ma trận chạy tuần tự và ghi đủ 2.250 kết quả, gồm 194 lượt hết ngân
sách planner và 0 lượt timeout.

## Lời giải đầu tiên

Mỗi ô ghi **tỉ lệ thành công**, thời gian trung vị (ms) và độ dài trung vị
trong không gian khớp (rad). Trung vị tính trên toàn bộ lượt, với giá trị
vô hạn cho lượt chưa có lời giải. Dữ liệu chi tiết nằm trong
[bảng tổng hợp](panda_summary.csv).

| Planner VAMP | Table pick | Bookshelf small | Cage |
| --- | --- | --- | --- |
| FCIT* | **100%** · 1,385 ms · 5,49 | **100%** · 2,232 ms · 6,19 | **100%** · 331,188 ms · 12,91 |
| AORRTC | **100%** · 0,435 ms · 7,20 | **87,6%** · 0,574 ms · 9,03 | **73,6%** · 1,308 ms · 17,91 |
| RRT-Connect | **100%** · 0,055 ms · 7,20 | **87,6%** · 0,126 ms · 9,03 | **73,6%** · 0,784 ms · 17,91 |

Trong ba môi trường, FCIT* cho đường đầu tiên ngắn hơn hai baseline
theo trung vị. RRT-Connect có thời gian trung vị thấp nhất. AORRTC lấy
lời giải đầu từ RRT-Connect nên hai planner trùng tỉ lệ thành công và
trung vị độ dài ở đây. [CDF](../../figures/as20/panda_success_cdf.pdf)
cho thấy tỉ lệ tìm được lời giải theo thời gian, kể cả các lượt thất bại
trong mẫu số.

Ở ngưỡng 0,05 sau hiệu chỉnh Holm, Mann–Whitney phân biệt FCIT* với mỗi
baseline ở 12/15 bài về độ dài và 13/15 bài về thời gian. Mỗi phép kiểm
định dùng 50 seed mỗi planner trên một bài. Các thống kê theo tổ hợp
môi trường–planner mô tả đúng 5 bài đã chọn của mỗi môi trường.
[Bảng kiểm định](panda_mann_whitney.csv)

## Đối chiếu Table I

Thứ tự thời gian giữa FCIT* và RRT-Connect cùng chiều với Table I của
paper. Cage cũng là môi trường chậm nhất của FCIT* ở cả hai bộ số liệu
(331 ms trong lần chạy này và 264 ms trong paper). Paper báo RRT-Connect
đạt 100% ở cả ba môi trường, trong khi lần chạy này đạt 87,6% ở
bookshelf small và 73,6% ở cage. Tỉ lệ ở đây gộp 50 seed trên mỗi bài
trong 5 bài đã chọn, với ngân sách planner nêu ở trên. Việc khác tập bài,
ngân sách và máy đo hạn chế so sánh trực tiếp các con số tuyệt đối.
Paper dùng randomized shortcutting và B-spline để làm mượt đường của
RRT-Connect, còn AS16 tắt path simplification theo §II.3. Khác biệt
này góp phần giải thích vì sao thứ tự độ dài trung vị đảo chiều.
AORRTC là baseline của dự án và không có hàng tương ứng trong Table I.
[Paper FCIT*](../../../docs/papers_md/2411.17902v2.md#table-i)

## Chi phí kiểm tra va chạm

Hình và bảng collision dùng thời gian của toàn bộ solve, gồm phần tối ưu
sau lời giải đầu của AORRTC. Tỷ trọng là median và IQR theo môi trường và
planner. Đo overhead trên bài 01 của mỗi môi trường, 10 cặp seed cho
mỗi planner với hai bản build Release ON/OFF. Các số âm trong bảng phản
ánh nhiễu thời gian đo. [Bảng overhead](panda_overhead.csv) ·
[Biểu đồ collision](../../figures/as20/panda_collision.pdf)

Năm nhóm vượt 10%. Chi phí đồng hồ đo trên cùng máy là 20 ns/lần gọi.
Bảng giữ số đo trực tiếp và số đã hiệu chỉnh ở năm nhóm vượt ngưỡng.
Hai nhóm solved của cage với AORRTC và RRT-Connect chỉ có hai cặp seed
mỗi nhóm, nên overhead ở hai nhóm này có độ bất định cao. Cả 90 cặp
ON/OFF khớp về trạng thái và khối lượng công việc. Trên bookshelf small,
pilot giải được cả 10 seed với AORRTC và RRT-Connect, nên không có
overhead riêng cho 31 lượt unsolved của mỗi planner trong ma trận.
Các lượt này giữ tỷ trọng thô khi tính trung vị và IQR.

Tỷ trọng collision checking trung vị của FCIT* trong cage là 14,8%.
Cage đồng thời có thời gian giải trung vị dài nhất của FCIT*, nên tỷ
trọng thấp vẫn có thể đi cùng thời gian kiểm tra va chạm tuyệt đối cao.
