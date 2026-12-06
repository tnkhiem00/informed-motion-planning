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

### Tái lập thực nghiệm AS13

Chạy từ thư mục gốc trên **macOS host** (Docker Desktop) hoặc **Linux host** (Docker Engine rootful local; không hỗ trợ rootless Docker ở chế độ chạy chính thức), với Python 3.9+ và Bash. Sau khi clone, chạy `docker compose build dev` để có image Ubuntu 22.04. Workflow lấy image ID của service `dev`, mount repository tại `/workspace` và dùng chính image đó cho cả đợt chạy. Điều kiện đo chính thức và hướng dẫn cài đặt nằm trong [docs/setup.md](docs/setup.md).

| Experiment | Planner, scene và seed | Số run | CSV + meta |
|---|---|---:|---:|
| Main | `rrt_star`, `informed_rrt_star`, `ompl_rrtconnect` × 12 scene ở `scenes/test` × seed 0–49 | 1.800 | 3.600 |
| Ablation OFAT | `informed_rrt_star` trên `c1_b` × 7 cấu hình × seed 0–49 | 350 | 700 |
| Tổng | Một process mỗi run, chạy tuần tự | 2.150 | 4.300 |

Hai planner RRT* của nhóm dùng gamma 1.1, goal bias 0.2 và bật rewire ở cấu hình chuẩn. Baseline OMPL RRT-Connect dùng đường exact gốc. Cả ba dùng eta/range 2.0, clearance step 0.2, log interval 20 ms và run ID bằng seed. Budget theo thời gian là 2.000 ms cho 2D và 5.000 ms cho 3D/4D. Tổng planning budget danh nghĩa là 6.100.000 ms.

Reference ablation chạy riêng 50 lần. Mỗi biến thể chỉ đổi một tham số từ reference. Các ID là `ablation_reference`, `ablation_gamma_05`, `ablation_gamma_2`, `ablation_gamma_4`, `ablation_bias_0`, `ablation_bias_005` và `ablation_no_rewire`. Tham số chuẩn lấy từ `scripts/as14_selected.py`. Ma trận và argv nằm trong `scripts/experiments.py`.

**Preflight trên host**

```bash
python3 -B scripts/run_experiments.py --dry-run --experiment main
python3 -B scripts/run_experiments.py --dry-run --experiment ablation
bash scripts/env_info.sh --host
bash scripts/reproduce_all.sh --quick
```

Dry-run in từng lệnh cùng đường dẫn dự kiến. Quick build Release, chạy CTest và các bộ test Python, sau đó chạy ba planner và cả bảy cấu hình ablation trên `c1_b`, seed 0. Kết quả gồm 10 cặp CSV/meta, manifest, host record, `env.txt` và một dòng chi phí tham chiếu. Mỗi revision có một thư mục `build-as13-quick/<12-ký-tự-đầu-của-HEAD>/`, trong đó `build/` chứa executable quick và `results/` chứa dữ liệu quick. AS11 cần thống nhất cách đọc manifest quick và ghi bảng/hình vào root riêng trước khi nghiệm thu phân tích quick.

**Chạy thực nghiệm chính thức**

```bash
bash scripts/reproduce_all.sh --full --raw-only
```

Lệnh trên build, test, ghi môi trường, chạy main rồi ablation bằng cùng executable, sinh chi phí tham chiếu cho tám scene test 2D bằng `imp_optimal`, và verify toàn bộ manifest. Mọi đợt chạy tái lập mới trên macOS (Docker Desktop) hoặc Linux (Docker Engine rootful local) đều phải chạy từ trạng thái sạch và giữ nguyên Git revision, binary, cấu hình máy host và Docker trong suốt toàn bộ đợt đo. Để tiếp tục một lần chạy bị ngắt, chạy lại cùng lệnh trên cùng checkout, máy và image. Khi đã có manifest, workflow dùng lại binary trong thư mục build ban đầu. Runner kiểm tra provenance và từng cặp CSV/meta trước khi skip. Nếu một cặp thiếu file hoặc khác cấu hình, lỗi chỉ rõ đường dẫn cần kiểm tra. Run vô nghiệm hoàn tất hợp lệ vẫn được tính.

Khi đã có entry point thật của AS11 trên revision dùng cho thí nghiệm, chạy toàn bộ pipeline bằng:

```bash
bash scripts/reproduce_all.sh --full
```

Workflow kiểm tra `analysis/run_analysis.py` trước khi chạy full. Sau bước verify, workflow gọi `python3 analysis/run_analysis.py` tại `/workspace`, với input raw chỉ đọc gồm manifest và các cặp được liệt kê trong đó. Trạng thái hoàn tất end-to-end yêu cầu AS11 trả mã 0. Trên revision chưa tích hợp AS11, dùng `--full --raw-only` để bàn giao dữ liệu cho Hoàng.

**Bàn giao và kiểm tra lại**

- AS05 ghi `results/raw/<experiment>/<planner>/<scene>_<seed>.csv` và file `.meta` cùng tên.
- AS13 quản lý `results/raw/as13_manifest.json` và `results/raw/as13_host.json`. Đường dẫn CSV/meta trong manifest tính từ `results/raw/`. AS11 nhóm theo experiment và planner để giữ riêng reference ablation. AS12 dùng workflow animation riêng qua `bash scripts/make_demo_videos.sh`.
- `results/env.txt` là JSON đọc được bằng trình soạn thảo. Trường `provenance` dùng cùng contract với manifest, gồm Git revision, source state, hash executable/config và môi trường. Phần quan sát bổ sung ghi toolchain, linker, phiên bản thư viện và RAM khả dụng ở lần ghi đầu. CPU/RAM của Docker là tài nguyên engine báo về. Thông tin tùy chọn thiếu có giá trị `null`. Flags được ghi cho target của project. Flags dùng để build thư viện OMPL hệ thống chưa được xác minh.
- `results/optimal.csv` do AS07 sinh, nối với kết quả 2D qua `scene_id`. AS11 lấy success theo `first_solution_ms` trong budget và tài nguyên thực từ dòng có `peak_memory_kb`. Khi lấy cost tại budget, AS11 dùng quan sát tại hoặc trước mốc đó sau khi
  hiệu chỉnh jitter của timestamp RRT*. Xem [hướng dẫn phân tích AS11](analysis/README.md).

Để **chỉ verify** raw sau khi chạy, dùng lại binary, image và host record của đợt đo. Lệnh dưới chạy trên host, thu lại host record và đối chiếu với bản đã bàn giao trước khi xác minh:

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

**Bộ dữ liệu AS13 chính thức**

Bộ dữ liệu thực nghiệm AS13 chính thức cho revision `ff25a8e` (1.800 run main và 350 run ablation; tổng 2.150 run) được đo trên một máy Apple M4 MacBook trong container Ubuntu 22.04 (Docker Desktop) và phân phối qua GitHub Release thay vì lưu trực tiếp trong Git history:

- Archive trên GitHub Release (`as13-official-data-ff25a8e.tar.gz`): [as13-data-ff25a8e](https://github.com/tnkhiem00/informed-motion-planning/releases/tag/as13-data-ff25a8e)
- File SHA-256 checksum trong repository: `results/datasets/SHA256SUMS`

Sau khi tải về và đối chiếu checksum với `results/datasets/SHA256SUMS`, giải nén `as13-official-data-ff25a8e.tar.gz` tại thư mục gốc repository để khôi phục `results/raw/`, `results/env.txt` và `results/optimal.csv`.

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

Cả ba planner `rrt_star`, `informed_rrt_star` và `ompl_rrtconnect` đều chạy
được qua CLI cho scene 2D, 3D và 4D.
Lệnh chạy thử ở trên trả mã `0` và ghi CSV cùng file `rrt_star.meta`
chứa cấu hình đã dùng. Nếu run hoàn tất mà chưa tìm được
đường, CSV ghi `best_cost=inf`. Mã `2` báo đầu vào không hợp lệ, kể cả start
hoặc goal va chạm. Mã `1` báo lỗi I/O, đo lường hoặc thực thi. Dùng đường dẫn CSV
mới cho mỗi run. Định dạng đầu ra được mô tả trong
[Core Design §I.5](docs/specifications/design/2026-11-17-part1-core-design.md#i5-chạy-thực-nghiệm).

**Chạy OMPL RRT-Connect trên hành lang AS04.** Ví dụ trong Docker:

```bash
./build-docker/imp_bench --planner ompl_rrtconnect --scene scenes/tune/c2_w06_tune.scene \
  --seed 7 --run-id 1 --time-ms 300 --eta 3 --log-interval-ms 20 \
  --out results/raw/smoke/ompl_rrtconnect.csv
```

Baseline dùng `--time-ms` làm ngân sách duy nhất, `--eta` làm range, nhận
`--log-interval-ms` và `--clearance-step`. Các tùy chọn iteration/check limit,
goal bias, gamma, rewire và tree dump dành riêng cho hai planner AS06.
Mỗi lệnh chạy một process. CSV và `.meta` ghi `seed` gốc, còn `ompl_seed`
trong `.meta` là seed thực sự truyền vào OMPL trước khi dựng state space.
Seed 0 ánh xạ thành 1000003, mọi seed dương giữ nguyên. Hai seed gốc 0 và
1000003 cho cùng chuỗi OMPL; dải thí nghiệm 0–49 có 50 seed hiệu lực riêng.

**Đọc CSV của OMPL RRT-Connect (AS11).** Adapter gọi `solve()` một lần
với phần ngân sách còn lại sau setup trên đồng hồ planning của runner.
Trong OMPL 1.5.2, RRT-Connect gọi `isStartGoalPairValid()` khi hai cây đã nối
và trước khi dựng đường trả về. Adapter chụp thời gian tại lần chấp nhận đầu
tiên và chỉ ghi nhận lời giải khi cả status và problem definition xác nhận exact.
Timeout hoặc đường approximate cho `best_cost=inf`. Khi start trùng goal,
adapter vẫn giữ đường gốc của solver, có thể đi ra rồi trở về cùng điểm.

Runner dừng đồng hồ trước khi đo đường và đọc số node. Ba metric dùng chung
implementation với AS06 trên toàn bộ waypoint gốc. `nodes_expanded` ở dòng
hoàn tất là tổng số node đang lưu trong cây start và cây goal, gồm các gốc đã tạo.
OMPL để trống `iter` ở mọi dòng. `collision_checks` ở dòng hoàn tất là tổng
state checks và motion checks của cùng checker AS02.
`max_time_ms` trong file `.meta` là ngân sách cấu hình. `first_solution_ms`
trong cùng file là thời điểm đầu tiên tìm được đường tới đúng goal, để trống
nếu run kết thúc mà chưa có lời giải exact.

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

Ví dụ khi budget là 100 ms, interval 20 ms, lời giải exact đầu tiên ở 115 ms
và solver hoàn tất ở 125 ms, các dòng 20, 40, 60, 80 và 100 ms đều có
`best_cost=inf`. Tại budget 100 ms, `success=false`. Dòng 125 ms có
chi phí hữu hạn và `peak_memory_kb`, dùng để đọc thời điểm hoàn tất và số đo
tài nguyên cuối. File `.meta` ghi `first_solution_ms=115` và `elapsed_ms=125`.

Khi đọc cost/success tại mốc T trên lưới hoặc tại budget, chỉ dùng các quan sát
hoặc dòng replay có `elapsed_ms <= T`. Với T tùy ý giữa hai dòng, tái dựng
theo `first_solution_ms`. Trước mốc này (hoặc nếu trường trống), cost là `inf`
và success là false. Từ đúng mốc này, success là true và cost bằng độ dài của
đường exact duy nhất mà RRT-Connect trả về. Chẳng hạn, một run có interval
20 ms và `first_solution_ms=35` đã có lời giải tại T = 37 ms, dù CSV chỉ có
dòng replay tại 20 và 40 ms quanh mốc đó.

Mỗi run OMPL cho phép tối đa 1.000.000 mốc lưới, cộng tối đa một dòng đo riêng.
Runner báo lỗi cấu hình nếu vượt giới hạn để tránh sinh CSV quá lớn.
AS13 dùng tên CSV cuối để nhận biết run đã công bố thành công.

**Đọc tree dump của AS06 (AS12).** Dùng `--dump-tree FILE` cho run demo của
`rrt_star` hoặc `informed_rrt_star`. File không có header. Mỗi dòng là một
sự kiện, các trường cách nhau bằng dấu cách. Tọa độ và chi phí dùng dấu chấm
thập phân với độ chính xác `max_digits10` của `double`.

```text
<iter> add <id> <parent> <x0> ... <x_{D-1}>
<iter> rewire <id> <new_parent>
<iter> best <cost>
```

- Dòng đầu là `0 add 0 -1 <tọa độ start>`: node gốc có ID 0 và parent -1.
  Các lần `add` tiếp theo cấp ID tăng liên tiếp và nối node mới với một parent
  đã tồn tại. D lấy từ scene, tọa độ viết theo thứ tự các trục của scene.
- Replay theo thứ tự dòng. Từ iteration 1, một iteration có thể không phát
  sự kiện hoặc phát nhiều sự kiện. Giữ nguyên thứ tự của các dòng có cùng iter.
- `rewire` đổi cha của node có ID đã cho. Thay cạnh nối tới cha cũ bằng cạnh
  nối tới cha mới và giữ các hậu duệ trong cùng cây con.
- `best` ghi chi phí đường tốt nhất mỗi khi chi phí giảm. Sự kiện này có thể
  xuất hiện ở iteration không có `add`. Lấy tọa độ goal từ scene vì goal không
  nhất thiết có node ID. Khi start trùng goal, sau dòng gốc là `0 best 0`.

Kiểm thử CLI và hạ tầng runner bằng CTest.

```bash
ctest --test-dir build-docker -R '^(BenchCli|BenchRun|CsvLogger|BenchmarkMetadata)\.' --no-tests=error --output-on-failure
```

### Tính chi phí tham chiếu 2D — AS07

Sau khi build, chạy một hoặc nhiều scene để tạo bảng dùng cho optimality gap:

```bash
./build/imp_optimal --scene tests/data/example_2d.scene --out build/example-optimal.csv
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
  ./build/imp_optimal "${scenes_2d[@]}" --out build/example-optimal.csv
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

### Profiling CPU & Nghiệm thu Phần I — AS15

**CPU Profiling (`perf`, native Linux/WSL2):** chạy tách biệt với đợt đo AS13 trên máy có `perf` và `kernel.perf_event_paranoid <= 0`. Script tự build target Release kèm ký hiệu debug (`-O3 -DNDEBUG -g -fno-omit-frame-pointer`) tại `build-profile/`, tự kiểm tra hạ cấp ngầm của `perf` (qua `perf evlist`) khi dùng `--event auto`, và xuất `perf.data`, `perf_report.txt`, `metadata.json`.

```bash
# Profiling một run đơn lẻ
bash scripts/profile.sh --planner informed_rrt_star --scene scenes/test/c1_b.scene \
  --seed 0 --time-ms 10000 --out-dir results/profiling/custom

# Chạy đủ bộ 3 lớp C1 (c1_b), C2 (c2_w02), C3 (c3_4d_a)
bash scripts/profile.sh --suite --out-dir results/profiling --seed 0 --time-ms 10000
```

Kết quả và phân tích các hàm tốn CPU nhất được lưu tại `results/profiling/` và tổng hợp trong [báo cáo profiling AS15](results/profiling/README.md).

**Kiểm tra tiêu chí nghiệm thu Phần I (§I.9) & Unit test AS15:**

```bash
# Kiểm tra nhanh các đầu ra §I.9 trên workspace hiện tại
python3 -B scripts/verify_phase1.py

# Kiểm tra nghiêm ngặt trên workspace hiện tại (dùng video AS12 và bản tái lập sạch)
python3 -B scripts/verify_phase1.py \
  --videos-dir /tmp/imp-as15-repro/results/videos \
  --repro-dir /tmp/imp-as15-repro \
  --strict

# Kiểm tra nghiêm ngặt toàn bộ 5 tiêu chí trên bản tái lập sạch (gồm CTest/Python tests trong Docker)
# (Nếu kiểm tra trên workspace đã build theo docs/setup.md, bỏ --root và dùng mặc định --build-dir build-docker)
python3 -B scripts/verify_phase1.py \
  --root /tmp/imp-as15-repro \
  --run-tests --use-docker-tests --build-dir build-as13-repro \
  --videos-dir /tmp/imp-as15-repro/results/videos \
  --repro-dir /tmp/imp-as15-repro \
  --strict

# Chạy unit test cho profiling và công cụ nghiệm thu
python3 -B tests/test_profile.py -v
python3 -B tests/test_verify_phase1.py -v
```

Biên bản nghiệm thu Phần I chính thức được lưu tại [docs/acceptance-phase1.md](docs/acceptance-phase1.md).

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
