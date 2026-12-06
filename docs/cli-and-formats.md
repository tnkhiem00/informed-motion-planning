# Tham chiếu CLI, Định dạng Dữ liệu & Kiểm tra Raw

Tài liệu này gom các đặc tả kỹ thuật chi tiết về định dạng đầu ra, quy ước đọc CSV/tree-dump, dung sai tính chi phí tham chiếu 2D và xác minh dữ liệu thô (chuyển từ `README.md` để giữ trang chính gọn gàng).

---

## 1. Quy ước chạy & đọc CSV của `imp_bench` (RRT\*, Informed RRT\*, OMPL RRT-Connect)

### Mã thoát & tệp đầu ra
- Cả ba planner `rrt_star`, `informed_rrt_star` và `ompl_rrtconnect` hỗ trợ scene 2D, 3D và 4D.
- Mã `0`: chạy hoàn tất, ghi file `.csv` và file `.meta` cùng tên chứa cấu hình đã dùng. Nếu hết ngân sách mà chưa tìm được đường đi, CSV ghi `best_cost=inf`.
- Mã `2`: đầu vào không hợp lệ (bao gồm `start` hoặc `goal` va chạm).
- Mã `1`: lỗi I/O, đo lường hoặc thực thi.
- Dùng đường dẫn CSV mới cho mỗi run. Xem thêm [Core Design §I.5](specifications/design/2026-11-17-part1-core-design.md#i5-chạy-thực-nghiệm).

### Chi tiết adapter OMPL RRT-Connect (`ompl_rrtconnect`)
- Baseline dùng `--time-ms` làm ngân sách duy nhất, `--eta` làm range, nhận `--log-interval-ms` và `--clearance-step`. Các tùy chọn `--max-iterations`, `--max-collision-checks`, `--gamma-factor`, `--goal-bias`, `--no-rewire` và `--dump-tree` chỉ áp dụng cho `rrt_star` và `informed_rrt_star`.
- Mỗi lệnh chạy một process. CSV và `.meta` ghi `seed` gốc, còn `ompl_seed` trong `.meta` là seed thực sự truyền vào OMPL trước khi dựng state space: `seed=0` ánh xạ thành `1000003`, mọi seed dương giữ nguyên (dải thí nghiệm `0–49` có 50 seed hiệu lực riêng).
- Adapter gọi `solve()` một lần với phần ngân sách còn lại sau setup trên đồng hồ planning của runner. Trong OMPL 1.5.2, RRT-Connect gọi `isStartGoalPairValid()` khi hai cây đã nối và trước khi dựng đường trả về; adapter chụp thời gian tại lần chấp nhận đầu tiên và chỉ ghi nhận lời giải khi cả status và problem definition xác nhận *exact*. Timeout hoặc đường *approximate* cho `best_cost=inf`. Khi `start` trùng `goal`, adapter giữ đường gốc của solver.
- Runner dừng đồng hồ trước khi đo đường đi (`cost`, `clearance`, `smoothness`, dùng chung implementation với `RRT*`) và đếm số node. `nodes_expanded` ở dòng hoàn tất là tổng số node đang lưu trong cây start và cây goal (gồm các gốc). OMPL để trống `iter` ở mọi dòng. `collision_checks` ở dòng hoàn tất là tổng state checks và motion checks của cùng `CollisionChecker`.
- `max_time_ms` trong `.meta` là ngân sách cấu hình; `first_solution_ms` là thời điểm đầu tiên tìm được đường tới đúng goal (để trống nếu vô nghiệm); `elapsed_ms` trong `.meta` và `RunResult` luôn là thời gian planning thực tế.

### Quy ước đọc dòng hoàn tất & dòng replay trong CSV OMPL
- Runner xuất các mốc so sánh từ interval đầu tới hết `--time-ms`, kể cả mốc ngân sách khi không chia hết cho interval. Trước lời giải đầu, `cost=inf`; sau đó `cost`, `clearance`, `smoothness` thuộc cùng đường đi cố định. Nếu solver kết thúc sớm mà vô nghiệm, `cost=inf` đến hết ngân sách.
- **Lấy số đo cuối thực tế:** chọn dòng có `peak_memory_kb` khác trống. Dòng này nằm tại thời điểm solver kết thúc (có thể ở giữa CSV hoặc sau budget nếu solver dừng trễ). Các dòng replay để trống `iter`, `collision_checks`, `nodes_expanded` và `peak_memory_kb`.
  - *Ví dụ 1:* budget `100 ms`, interval `20 ms`, solver xong ở `12 ms` → CSV có các mốc `12, 20, 40, 60, 80, 100 ms`; chỉ dòng `12 ms` chứa số đo cuối.
  - *Ví dụ 2:* budget `100 ms`, interval `20 ms`, lời giải exact ở `115 ms`, kết thúc ở `125 ms` → các dòng `20..100 ms` có `best_cost=inf` (tại budget `100 ms`, `success=false`); dòng `125 ms` chứa chi phí hữu hạn và `peak_memory_kb`; `.meta` ghi `first_solution_ms=115` và `elapsed_ms=125`.
- **Truy vấn tại mốc thời gian $T$:** chỉ dùng các quan sát hoặc dòng replay có `elapsed_ms <= T`. Với $T$ bất kỳ giữa hai dòng, tái dựng theo `first_solution_ms` (trước mốc này `cost=inf, success=false`; từ mốc này trở đi `success=true` và `cost` bằng độ dài đường exact duy nhất).
- Mỗi run OMPL cho phép tối đa `1.000.000` mốc lưới cộng tối đa 1 dòng đo riêng để tránh sinh CSV quá lớn.

---

## 2. Định dạng file tree dump (`--dump-tree FILE`)

Dùng `--dump-tree FILE` với `rrt_star` hoặc `informed_rrt_star` để ghi lịch sử dựng cây phục vụ `analysis/animate.py`. File không có header; mỗi dòng là một sự kiện phân tách bằng dấu cách; tọa độ và chi phí dùng dấu chấm thập phân với độ chính xác `max_digits10` của `double`:

```text
<iter> add <id> <parent> <x0> ... <x_{D-1}>
<iter> rewire <id> <new_parent>
<iter> best <cost>
```

- Dòng đầu là `0 add 0 -1 <tọa độ start>`: node gốc có `id=0`, `parent=-1`. Các lần `add` tiếp theo cấp ID tăng liên tiếp và nối node mới vào một `parent` đã tồn tại. Số chiều `D` lấy từ scene.
- Replay đúng thứ tự dòng; một iteration có thể phát 0, 1 hoặc nhiều sự kiện (giữ nguyên thứ tự các dòng cùng `iter`).
- `rewire` đổi cha của node `id` sang `new_parent` và giữ nguyên cây con phía dưới.
- `best` ghi nhận mỗi lần `best_cost` giảm (có thể xuất hiện ở iteration không có `add`). Tọa độ goal lấy từ scene vì goal không nhất thiết có node ID riêng; khi `start` trùng `goal`, sau dòng gốc là `0 best 0`.

---

## 3. Chi tiết công cụ tính chi phí tham chiếu 2D (`imp_optimal`)

### Chạy hàng loạt tự lọc scene 2D trong Bash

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
  ./build-docker/imp_optimal "${scenes_2d[@]}" --out build-docker/example-optimal.csv
fi
```

### Quy ước đầu ra & giới hạn dung sai $\varepsilon$
- Chỉ nhận scene **2D**; file sai định dạng, scene khác 2D, trùng `scene_id`, hoặc đường dẫn `--out` trỏ trùng với file scene đầu vào (kể cả qua symlink/hardlink) sẽ báo lỗi và thoát khác `0`.
- CSV có header `scene_id,c_star` (ghi đè toàn bộ bảng, không nối thêm). Không tìm thấy đường hoặc `start`/`goal` nằm trong/trên biên vật cản sẽ ghi `inf`.
- Thuật toán xây Visibility Graph gồm `start`, `goal` và 4 góc mỗi hộp dịch ra ngoài theo từng trục một khoảng $\varepsilon = 10^{-6} \times \text{cạnh lớn nhất của bounds}$ (theo thiết kế §I.4.8), dùng `CollisionChecker` của nhóm để kiểm tra từng cạnh rồi chạy Dijkstra. Với $n$ hộp, đồ thị có tối đa $4n + 2$ đỉnh; thời gian dựng cạnh $O(n^3)$, bộ nhớ $O(n^2)$.
- Khi có khe hẹp, $\varepsilon$ tự giảm xuống không quá $1/4$ khoảng cách dương nhỏ nhất giữa các tọa độ bounds, biên hộp và `start`/`goal` trên từng trục (nếu phép cộng làm tròn về tọa độ cũ thì lấy số thực biểu diễn được liền kề theo hướng ra ngoài).
- Do chạm biên vật cản được tính là va chạm, `c_star` là chi phí tham chiếu với dung sai $\varepsilon$ (xấp xỉ giới hạn khi $\varepsilon \to 0$). Các scene có khe ở giới hạn độ phân giải số thực hoặc hình học chồng lấn phức tạp cần kiểm tra riêng nếu ra `inf`.

---

## 4. Cấu trúc dữ liệu thô & lệnh chỉ verify manifest (AS13)

- Mỗi run ghi `results/raw/<experiment>/<planner>/<scene>_<seed>.csv` và `.meta` cùng tên.
- `results/raw/as13_manifest.json` và `results/raw/as13_host.json` lưu danh mục run và provenance; `results/env.txt` là file JSON ghi Git revision, trạng thái mã nguồn, hash binary/config, toolchain, thư viện và tài nguyên host/Docker.
- Chế độ `bash scripts/reproduce_all.sh --quick` tạo thư mục tách biệt theo commit tại `build-as13-quick/<12-ký-tự-đầu-HEAD>/` gồm `build/` và `results/` (10 cặp CSV/meta, manifest, `env.txt`, 1 dòng `optimal.csv`).
- Để **chỉ xác minh** lại bộ raw sau khi chạy bằng đúng binary, Docker image và host record của đợt đo:

```bash
(
  set -euo pipefail
  bash scripts/env_info.sh --host | python3 -c 'import json,sys; sys.exit(0 if json.load(sys.stdin) == json.load(open("results/raw/as13_host.json")) else "host record changed")'
  image=$(python3 -c 'import json; print(json.load(open("results/raw/as13_host.json"))["image_id"])')
  docker run --rm --user "$(id -u):$(id -g)" -v "$PWD:/workspace" -w /workspace "$image" \
    python3 -B scripts/run_experiments.py --verify --binary build-as13-repro/imp_bench \
    --host-record results/raw/as13_host.json
)
```
