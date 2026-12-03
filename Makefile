VENV ?= .venv
PY ?= $(if $(wildcard $(VENV)/bin/python),$(VENV)/bin/python,python3)
UV := $(shell command -v uv 2>/dev/null)
RUN = PYTHONPATH=src $(PY) -m arm_tax_stats

.PHONY: help install all catalog fetch build translate docs notebook notebooks-generate lab snapshot decompress qc lint clean

help:
	@echo "make install   create $(VENV) and install the package"
	@echo "make all       catalog -> fetch -> build -> translate -> build -> docs -> notebooks -> snapshot"
	@echo "make catalog   collect SRC pages and API manifests"
	@echo "make fetch     download every catalogued source workbook"
	@echo "make build     rebuild data/arm_tax_stats.duckdb from local raw data"
	@echo "make translate update the persistent hy/en/ru translation memory"
	@echo "make docs      generate inventories and the data dictionary"
	@echo "make notebook  execute docs/{en,hy,ru}/examples.ipynb and save outputs"
	@echo "make lab       open a notebook in JupyterLab (LANG=en, hy or ru)"
	@echo "make snapshot  export all tables/views as Parquet and compress DuckDB with ZStandard"
	@echo "make decompress restore DuckDB from .duckdb.zst (after make clean)"
	@echo "make qc        run database quality checks"
	@echo "make lint      run ruff"

install:
ifdef UV
	$(UV) venv --allow-existing --python 3.12 $(VENV)
	$(UV) pip install --python $(VENV)/bin/python -e '.[dev,notebook]'
else
	python3 -m venv $(VENV)
	$(VENV)/bin/python -m pip install -e '.[dev,notebook]'
endif

all: catalog fetch build translate build docs notebook snapshot

catalog:
	$(RUN) catalog

fetch:
	$(RUN) fetch

build:
	$(RUN) build

translate:
	$(RUN) translate

docs:
	$(RUN) docs

notebooks-generate:
	$(PY) scripts/generate_notebooks.py

notebook:
	$(PY) scripts/run_notebook.py

NOTEBOOK_LANG := $(if $(filter en hy ru,$(LANG)),$(LANG),en)
lab:
	$(VENV)/bin/jupyter trust docs/$(NOTEBOOK_LANG)/examples.ipynb
	$(VENV)/bin/jupyter lab --config scripts/jupyter_lab_config.py docs/$(NOTEBOOK_LANG)/examples.ipynb

snapshot:
	$(RUN) snapshot

decompress:
	$(RUN) decompress

qc:
	$(RUN) qc

lint:
	$(PY) -m ruff check src scripts

clean:
	rm -f data/arm_tax_stats.duckdb data/*.building.duckdb data/*.duckdb.wal
