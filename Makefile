.PHONY: all data test lint analysis report clean

all: data test analysis report

data:
	uv run python scripts/download_data.py

test:
	uv run pytest

lint:
	uv run ruff check .
	uv run ruff format --check .

analysis:
	uv run python scripts/run_analysis.py

report:
	cd reports && tectonic report.tex
	cd review && tectonic review_memo.tex

clean:
	rm -f reports/generated/* reports/figures/*
