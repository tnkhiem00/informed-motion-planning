# Cài đặt môi trường

Môi trường chuẩn: Ubuntu 22.04, GCC 11, CMake 3.22, Eigen3, OMPL (C++), Python 3.10 — theo thiết kế Phần I §I.1.
Nhóm dùng nhiều hệ điều hành nên **khuyến nghị Docker**; trên Ubuntu 22.04 có thể cài trực tiếp.

## Cách 1 — Docker (Linux, macOS, Windows)

Yêu cầu: Docker Desktop (macOS/Windows) hoặc Docker Engine + Compose plugin (Linux).
Windows: bật WSL2 và **clone repo bên trong WSL** (không clone vào `C:\`).

```bash
docker compose build            # lần đầu ~5-8 phút (tải OMPL/Boost)
docker compose run --rm dev     # mở shell trong container, repo nằm ở /workspace
```

Trong container:

```bash
cmake -S . -B build-docker -DCMAKE_BUILD_TYPE=Release
cmake --build build-docker --parallel
ctest --test-dir build-docker --output-on-failure
```

**Cài thành công** khi lệnh cuối in ra:

```
100% tests passed, 0 tests failed out of 16
```

(Số test tăng dần khi mọi người thêm module.) Lần đầu cấu hình cần mạng để tải GoogleTest.

Chạy một lệnh mà không cần mở shell (cấu hình + build + test):

```bash
docker compose run --rm dev bash -c "cmake -S . -B build-docker && cmake --build build-docker --parallel && ctest --test-dir build-docker"
```

Jupyter (xem đồ thị tương tác trong trình duyệt):

```bash
docker compose up jupyter       # mở link http://127.0.0.1:8888/lab?token=... in ra terminal
```

Trong notebook, cell đầu tiên gõ `%matplotlib widget`.

### Tắt / dọn dẹp

| Đang chạy | Cách tắt |
|---|---|
| Shell (`docker compose run --rm dev`) | `exit` hoặc `Ctrl+D` — container tự xoá nhờ `--rm` |
| Jupyter (`docker compose up jupyter`) | `Ctrl+C`, rồi `docker compose down` |

```bash
docker compose ps               # xem container nào còn đang chạy
docker compose down             # tắt và xoá mọi container của project
docker image rm imp-dev:latest  # xoá hẳn image khi không dùng nữa
```

Code và kết quả nằm trên máy thật (repo được mount vào `/workspace`), nên tắt hay xoá container **không mất dữ liệu**.

Linux: nếu user của bạn không có UID 1000 (kiểm tra bằng `id -u`), tạo file `.env` cạnh `compose.yaml`:

```
HOST_UID=<id -u>
HOST_GID=<id -g>
```

## Cách 2 — Ubuntu 22.04 cài trực tiếp

Chỉ dùng cho **Ubuntu 22.04**. Bản Ubuntu khác (20.04, 24.04…) có phiên bản GCC/OMPL khác thiết kế → dùng Docker.

```bash
sudo apt install build-essential cmake git libeigen3-dev libompl-dev libgtest-dev \
    libboost-serialization-dev libboost-filesystem-dev libboost-system-dev python3-pip ffmpeg
pip3 install -r analysis/requirements.txt
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel
ctest --test-dir build --output-on-failure
```

## Ghi chú

1. **Thư mục build**: trong Docker dùng `build-docker/`, trên máy thật dùng `build/`. Không dùng chung một thư mục vì đường dẫn trong `CMakeCache.txt` khác nhau (`/workspace` và đường dẫn thật), CMake sẽ báo lỗi.
2. **Không có mạng**: GoogleTest mặc định tải qua `FetchContent`. Khi offline, thêm `-DIMP_USE_SYSTEM_GTEST=ON` (image đã cài sẵn `libgtest-dev`).
3. **Benchmark AS13**: quy trình tái lập đầy đủ hỗ trợ cả **macOS (Docker Desktop)** và **Linux (Docker Engine rootful local)** với container Ubuntu 22.04 (không hỗ trợ rootless Docker hay Docker từ xa ở chế độ chạy chính thức). Bộ dữ liệu chính thức của nhóm được đo tuần tự trên cùng một máy Apple M4 MacBook trong container Ubuntu 22.04 của Docker Desktop (số đo phản ánh môi trường Docker trên macOS này, không đồng nhất hiệu năng với Ubuntu native). Mọi đợt đo hoặc tái lập mới cần chạy trọn bộ 2.150 run tuần tự trên cùng một máy (cắm sạc, hạn chế tải nặng, không chạy profiling trong lúc đo) và giữ nguyên Git revision, Docker image, cấu hình CPU/RAM của Docker và binary Release trong suốt đợt chạy. Thông tin host và môi trường container được `scripts/env_info.sh` thu thập tự động cho từng đợt chạy và lưu trong `results/env.txt` cùng `results/raw/as13_host.json` để bàn giao.
4. **Đồ thị**: không mở được cửa sổ đồ thị từ container (`MPLBACKEND=Agg`). Mọi hình và animation lưu ra file (`.png`, `.mp4`) trong `results/`, rồi mở bằng máy thật.
5. **Khi sửa `analysis/requirements.txt` hoặc `env/Dockerfile`**, mọi người chạy lại `docker compose build`.
6. **Profiling (`perf`, AS15)**: thực hiện trên môi trường Linux phù hợp, ở máy riêng hoặc thời điểm khác với benchmark AS13. Chạy `perf` trong container cần thêm quyền (`--cap-add PERFMON` hoặc `--privileged`) và bản `perf` khớp kernel máy thật — đơn giản nhất là chạy profiling native trên máy Ubuntu.
7. **macOS Apple Silicon (M1/M2/M3…)**: image tự build bản arm64, không cần chỉnh gì. Lần build đầu có thể lâu hơn.

## Lỗi thường gặp

| Lỗi | Cách xử lý |
|---|---|
| `Cannot connect to the Docker daemon` | Docker Desktop chưa mở (macOS/Windows), hoặc `sudo systemctl start docker` (Linux) |
| `permission denied ... docker.sock` (Linux) | `sudo usermod -aG docker $USER`, đăng xuất rồi đăng nhập lại |
| File trong repo bị đổi chủ thành `root` / không ghi được | UID khác 1000 → tạo file `.env` như ở trên |
| `CMakeCache.txt directory ... is different` | Đang dùng chung thư mục build giữa Docker và máy thật → xoá thư mục đó, xem ghi chú 1 |
| Tải GoogleTest thất bại (`FetchContent`, lỗi mạng) | Thêm `-DIMP_USE_SYSTEM_GTEST=ON` khi cấu hình |
| Script `.sh` báo `bad interpreter: /bin/bash^M` (Windows) | Repo bị clone ngoài WSL → clone lại bên trong WSL |
| `port 8888 ... already allocated` | Jupyter khác đang chạy → `docker compose down` hoặc tắt Jupyter kia |
| Sửa `Dockerfile`/`requirements.txt` của người khác mà container không thấy | Chạy lại `docker compose build` |

Gặp lỗi khác: gửi nguyên văn output kèm hệ điều hành vào nhóm, hoặc ghi vào PR.
