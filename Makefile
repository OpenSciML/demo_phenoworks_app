.PHONY: check

check:
	uv lock --check
	uv run python -m py_compile main.py api_usage.py
