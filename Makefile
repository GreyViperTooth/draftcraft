# Development targets, following the Starcraft team's starbase conventions.

.PHONY: setup
setup:  ## Install the project and dev dependencies
	uv sync

.PHONY: format
format:  ## Auto-format and auto-fix the source
	uv run ruff format src tests
	uv run ruff check --fix src tests

.PHONY: lint
lint:  ## Run all linters
	uv run ruff format --check src tests
	uv run ruff check src tests
	uv run mypy src

.PHONY: test
test:  ## Run the test suite
	uv run pytest

.PHONY: clean
clean:  ## Remove build artifacts and caches
	rm -rf build dist *.egg-info .pytest_cache .mypy_cache .ruff_cache
	find . -type d -name __pycache__ -not -path './.venv/*' -exec rm -rf {} +

.PHONY: help
help:  ## Show this help
	@grep -E '^[a-z]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "%-10s %s\n", $$1, $$2}'
