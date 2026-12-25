# Khung Báo cáo Kỹ thuật LaTeX (`report/`)

Khung báo cáo đủ **9 phần theo SRS §6.2**, viết bằng **Tiếng Việt** (`pdflatex` + `utf8` + `T5` / `babel[vietnamese]`), tương thích đồng thời với **Overleaf**, **TeX Live nội bộ** và **Docker**.

Xem dàn ý chi tiết và bảng ký hiệu đầy đủ tại [`OUTLINE.md`](OUTLINE.md).

## 1. Cấu trúc thư mục

```text
report/
├── OUTLINE.md          # Dàn ý chi tiết 9 phần, phân công & bảng ký hiệu chung
├── README.md           # Hướng dẫn biên dịch và quy ước viết (file này)
├── Dockerfile          # Image nhẹ (texlive:latest-medium + vntex/babel-vietnamese/ieeetran/multirow)
├── Makefile            # Lệnh `make pdf` / `make pdf-docker` / `make clean`
├── main.tex            # File chính lắp ghép đúng 9 chương SRS
├── preamble.tex        # Gói LaTeX, tiếng Việt, định dạng & cơ chế \inputpart / \ifpart
├── macros.tex          # Macro ký hiệu toán học & tên thuật toán dùng chung
├── references.bib      # Cơ sở dữ liệu BibTeX chuẩn (15 tài liệu gốc)
├── figures/            # Ảnh bổ sung (vd. ảnh tĩnh AS12); 34 PDF trong ../results/figures/ dùng trực tiếp
└── sections/
    ├── khiem.tex       # §1, §2, §3.1, §4.1–4.2, §6.3, §7, Phụ lục A–C
    ├── vuong.tex       # §3.2, §4.3
    ├── long.tex        # §3.3, §4.4
    ├── bao.tex         # §5.1–5.2, §6.1
    └── hoang.tex       # §5.3–5.4, §6.2
```

## 2. Quy ước viết cho 5 thành viên (tránh xung đột Git)

1. **Chỉ chỉnh sửa file `report/sections/<tên>.tex` của mình** (và chỉ thêm entry vào `references.bib` nếu có nguồn mới).
2. **Giữ nguyên các thẻ `\ifpart{<tên_mảnh>} ... \fi`** trong file của mình — đây là mốc để `main.tex` lắp đúng vị trí trong 9 chương SRS.
   - Khi viết xong một tiểu mục, xoá khối `\todooutline{...}{...}` tương ứng.
   - Không viết các lệnh TeX nguyên thuỷ `\if...` chưa đóng trong nội dung; các lệnh thuật toán viết hoa `\If{...}\Else...\EndIf` của `algpseudocode` hoạt động bình thường.
3. **Dùng macro trong `macros.tex`** để đồng nhất ký hiệu cả nhóm: ví dụ `\Xfree`, `\cbest`, `\cstar`, `\rn`, `\RRTstar`, `\IRRTstar`, `\FCITstar`, `\optgap`, `\Ncc`.
4. **Chèn hình ảnh**:
   - Toàn bộ 34 đồ thị PDF của AS11 nằm sẵn trong `../results/figures/` đã được khai báo vào `\graphicspath`, chỉ cần gọi `\includegraphics[width=\linewidth]{runtime_loglog.pdf}`.
   - Nếu cần chèn ảnh tĩnh từ AS12 (hoặc hình mới của Phần II), copy vào `report/figures/` rồi gọi trực tiếp tên file.
5. **Bảng số liệu ngắn gọn**: không nhúng các bảng raw quá rộng/dài (`as11_summary.tex` 34 cột, `as11_mann_whitney.tex` 114 dòng) vào thân bài; chỉ trình bày bảng tóm tắt chuẩn `booktabs` trong §5, còn bảng đầy đủ đã có link dẫn thẳng tới repository ở Phụ lục C.

## 3. Cách biên dịch ra PDF

### Cách 1: Dùng `Makefile` (tự động chọn `latexmk` trên máy hoặc Docker)
```bash
cd report
make pdf
```

### Cách 2: Biên dịch trực tiếp bằng Docker (không cần cài TeX Live)
```bash
cd report
make pdf-docker
```

### Cách 3: Dùng Overleaf
- Upload thư mục `report/` cùng thư mục `results/figures/` (hoặc đổi `\graphicspath` sang `figures/` sau khi copy các PDF cần dùng), giữ trình biên dịch mặc định **pdfLaTeX**, file chính là `main.tex`.
