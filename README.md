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

### Chạy một lượt benchmark — AS05

`imp_bench` chạy một planner trên một scene 2D, 3D hoặc 4D với seed và ngân sách
chỉ định. Sau khi cấu hình theo [hướng dẫn Docker](docs/setup.md#cách-1--docker-linux-macos-windows),
chạy các lệnh dưới đây từ `/workspace`. Nếu build trực tiếp trên Ubuntu, thay
`build-docker` bằng `build`.

```bash
cmake --build build-docker --parallel
./build-docker/imp_bench --help
./build-docker/imp_bench \
  --planner rrt_star --scene tests/data/example_2d.scene \
  --seed 0 --run-id 0 --time-ms 20 --out results/raw/smoke/rrt_star.csv
echo $?
```

CLI nhận ba ID `rrt_star`, `informed_rrt_star` và `ompl_rrtconnect`. Trước khi
ghép adapter, lệnh chạy thử in `rrt_star unavailable for dimension 2`, trả mã
`3` và không tạo output. Sau khi ghép, run hoàn tất trả mã `0` và ghi CSV cùng
file `rrt_star.meta` chứa cấu hình đã dùng. Nếu run hoàn tất mà chưa tìm được
đường, CSV ghi `best_cost=inf`. Mã `2` báo đầu vào không hợp lệ, kể cả start
hoặc goal va chạm. Mã `1` báo lỗi I/O, đo lường hoặc thực thi. Dùng đường dẫn CSV
mới cho mỗi run. Định dạng đầu ra được mô tả trong
[Core Design §I.5](docs/specifications/design/2026-11-17-part1-core-design.md#i5-chạy-thực-nghiệm).

**Đọc CSV của OMPL RRT-Connect.** AS09 gọi `solve()` một lần với phần ngân sách
thời gian còn lại, dùng chung đồng hồ và checker của runner. Cả ba adapter lấy
`first_solution_ms` từ đồng hồ planning ngay khi tìm được đường tới đúng goal
và đo đường tốt nhất trong callback khi đồng hồ tạm dừng.

AS05 xuất các mốc so sánh từ interval đầu tới hết `--time-ms`, kể cả mốc ngân
sách khi nó không chia hết cho interval. Trước lời giải đầu, cost là `inf`.
Sau đó, cost, clearance và smoothness đều thuộc cùng đường cố định. Nếu solver
kết thúc sớm mà vô nghiệm, cost vẫn là `inf` đến hết ngân sách.

Để lấy **số đo cuối thực tế**, AS11 chọn dòng có `peak_memory_kb` khác trống.
Dòng này nằm tại thời điểm solver kết thúc, có thể ở giữa CSV hoặc sau budget
nếu solver dừng trễ. Mốc lưới trùng thời điểm kết thúc chỉ xuất hiện một lần.
Các dòng tái dựng để trống `iter`, `collision_checks`, `nodes_expanded` và
`peak_memory_kb`. Ví dụ, solver kết thúc ở 12 ms với budget 100 ms và interval
20 ms tạo các dòng 12, 20, 40, 60, 80, 100 ms. Chỉ dòng 12 ms chứa số đo cuối.
`elapsed_ms` trong `.meta` và `RunResult` luôn là thời gian planning thực tế.

Mỗi run OMPL cho phép tối đa 1.000.000 mốc lưới, cộng tối đa một dòng đo riêng.
Runner báo lỗi cấu hình nếu vượt giới hạn để tránh sinh CSV quá lớn.
AS13 dùng tên CSV cuối để nhận biết run đã công bố thành công.

Kiểm thử CLI và hạ tầng runner bằng CTest.

```bash
ctest --test-dir build-docker -R '^(BenchCli|BenchRun|CsvLogger|BenchmarkMetadata)\.' --no-tests=error --output-on-failure
```

### Tính chi phí tham chiếu 2D — AS07

Sau khi build, chạy một hoặc nhiều scene để tạo bảng dùng cho optimality gap:

```bash
./build/imp_optimal --scene tests/data/example_2d.scene --out results/optimal.csv
ctest --test-dir build -R '^Optimal' --output-on-failure
```

Để chạy hàng loạt trong Bash, lọc theo dòng `dim` trong nội dung scene, vì
bộ benchmark có cả 2D, 3D và 4D:

```bash
mapfile -d '' scenes_2d < <(
  find scenes/tune scenes/test -type f -name '*.scene' -print0 |
  while IFS= read -r -d '' scene; do
    if awk '$1 == "dim" { sub(/#.*/, "", $0); if (NF == 2 && $2 == 2) ok = 1; exit }
            END { exit !ok }' "$scene"; then
      printf '%s\0' "$scene"
    fi
  done
)
if ((${#scenes_2d[@]})); then
  ./build/imp_optimal "${scenes_2d[@]}" --out results/optimal.csv
fi
```

Chỉ truyền scene **2D**; nếu dùng Docker thì thay `build` bằng `build-docker`.
CSV có header `scene_id,c_star`, trong đó `scene_id` là tên file bỏ đuôi `.scene`.
Không tìm được đường thì ghi `inf`; start/goal nằm trong hoặc trên biên vật cản
cũng cho `inf`. File sai định dạng, scene khác 2D hoặc trùng ID sẽ báo lỗi và
thoát với mã khác 0. Đầu ra trỏ tới cùng file với bất kỳ scene đầu vào nào
(kể cả qua symlink hoặc hard link) cũng bị từ chối. Mỗi lần chạy ghi lại
toàn bộ bảng, không nối thêm dòng.

Công cụ nối các cặp đỉnh nhìn thấy nhau, dùng `CollisionChecker` của nhóm để
kiểm tra từng cạnh, rồi chạy Dijkstra tìm tổng độ dài nhỏ nhất. Các đỉnh gồm
start, goal và bốn góc mỗi hộp dịch ra ngoài theo từng trục một khoảng
`ε = 1e-6 × cạnh lớn nhất của bounds`, theo thiết kế §I.4.8. Khi có khe hẹp,
ε được giảm xuống không quá một phần tư khoảng cách dương nhỏ nhất giữa
các toạ độ bounds, biên hộp và start/goal trên từng trục. Nhờ vậy, góc không
bị dịch ra ngoài khe chỉ vì ε mặc định quá lớn. Nếu phép cộng làm tròn về
toạ độ cũ, dùng số thực biểu diễn được liền kề theo hướng ra ngoài.
Góc không hợp lệ bị loại. Với `n` hộp, đồ thị có tối đa `4n + 2` đỉnh; dựng cạnh tốn O(n³)
vì mỗi phép kiểm tra đoạn phải xét các hộp, bộ nhớ O(n²).

Do chạm vật cản được tính là va chạm, đường đi qua góc hộp chỉ là giới hạn
khi ε tiến về 0. Giá trị `c_star` ở đây là chi phí tham chiếu với dung sai ε;
không phải giá trị tối ưu chính xác tuyệt đối. Khe ở giới hạn độ phân giải
số thực hoặc hình học chồng lấn phức tạp vẫn cần được kiểm tra riêng:
`inf` chỉ nói rằng đồ thị không tìm thấy đường. Cần kiểm tra các scene này
trước khi dùng bảng để kết luận về tính khả thi hoặc optimality gap.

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
