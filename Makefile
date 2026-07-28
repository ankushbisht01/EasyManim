.PHONY: setup test lint format docs clean

setup:
	pip install -e ".[dev]"
	pre-commit install

test:
	pytest tests/ --cov=easymanim --cov-report=xml --cov-report=term

lint:
	ruff check .
	mypy src/

format:
	ruff format .

docs:
	mkdocs serve

clean:
	rm -rf .pytest_cache .ruff_cache .mypy_cache .coverage coverage.xml
	find . -type d -name "__pycache__" -exec rm -rf {} +
	rm -rf dist build *.egg-info
