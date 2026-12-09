# Makefile biên dịch báo cáo LaTeX (AS17)
# - `make pdf`: tự dùng latexmk trên máy nếu có đủ gói tiếng Việt (t5enc), ngược lại dùng Docker
# - `make pdf-docker`: build image nhẹ imp-report-tex:latest (từ texlive:latest-medium) và biên dịch
# - `make clean`: dọn các file tạm LaTeX (giữ lại main.pdf)
# - `make distclean`: dọn toàn bộ kể cả main.pdf

TEX_IMAGE ?= imp-report-tex:latest
REPO_ROOT := $(abspath $(CURDIR)/..)

.PHONY: pdf pdf-local pdf-docker docker-image clean distclean

pdf:
	@if command -v latexmk >/dev/null 2>&1 && command -v pdflatex >/dev/null 2>&1 && kpsewhich t5enc.def >/dev/null 2>&1; then \
		$(MAKE) pdf-local; \
	else \
		echo "Không tìm thấy latexmk/pdflatex hoặc gói tiếng Việt (t5enc) trên host; chuyển sang Docker ($(TEX_IMAGE))..."; \
		$(MAKE) pdf-docker; \
	fi

pdf-local:
	latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex

docker-image:
	@if ! docker image inspect $(TEX_IMAGE) >/dev/null 2>&1; then \
		echo "Đang dựng image $(TEX_IMAGE) từ report/Dockerfile..."; \
		docker build -t $(TEX_IMAGE) -f Dockerfile .; \
	fi

pdf-docker: docker-image
	docker run --rm \
		-u "$$(id -u):$$(id -g)" \
		-v "$(REPO_ROOT):/work" \
		-w /work/report \
		$(TEX_IMAGE) \
		latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex

clean:
	rm -f *.aux *.bbl *.blg *.fdb_latexmk *.fls *.log *.out *.toc *.lof *.lot *.synctex.gz

distclean: clean
	rm -f main.pdf
