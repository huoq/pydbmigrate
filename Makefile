.PHONY: install test lint clean

install:
	pip install -e .

test:
	python -m pytest tests/ -v

lint:
	ruff check src/ tests/

clean:
	rm -rf __pycache__ .pytest_cache *.egg-info dist build
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
