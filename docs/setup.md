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

Chạy một lệnh mà không cần mở shell:

```bash
docker compose run --rm dev bash -c "cmake --build build-docker && ctest --test-dir build-docker"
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
3. **Benchmark chính thức** chỉ chạy trên một máy Ubuntu (native hoặc Docker trên Linux). Trên macOS/Windows, Docker chạy qua máy ảo nên thời gian đo bị lệch. Báo cáo ghi rõ cấu hình máy benchmark.
4. **Đồ thị**: không mở được cửa sổ đồ thị từ container (`MPLBACKEND=Agg`). Mọi hình và animation lưu ra file (`.png`, `.mp4`) trong `results/`, rồi mở bằng máy thật.
5. **Khi sửa `analysis/requirements.txt` hoặc `env/Dockerfile`**, mọi người chạy lại `docker compose build`.
6. **Profiling (`perf`, AS15)**: chạy `perf` trong container cần thêm quyền (`--cap-add PERFMON` hoặc `--privileged`) và bản `perf` khớp kernel máy thật — đơn giản nhất là chạy profiling native trên máy Ubuntu.
