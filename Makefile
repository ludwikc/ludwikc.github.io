OPE := vendor/ope/.venv/bin/ope
PYTHON := vendor/ope/.venv/bin/python
.PHONY: setup check build serve pages
setup:
	uv sync --project vendor/ope --python 3.12 --locked --extra site --no-dev --no-editable

check: setup
	$(OPE) doctor
	$(OPE) check --json

build: check
	$(OPE) build
	$(PYTHON) verify_site.py

serve: check
	$(OPE) serve --port 8000

pages: build
	test ! -e pages && test ! -L pages
	$(PYTHON) package_pages.py
