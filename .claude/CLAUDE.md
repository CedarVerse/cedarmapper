# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

CedarMapper is a CLI tool that generates repository structure overviews for LLM consumption. It analyzes directory trees, counts words in text files, and produces either flat or tree-formatted output with flexible sorting and filtering options.

## Development Commands

### Setup
```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies (editable mode)
make install
```

### Testing
```bash
# Run full test suite with coverage
make test

# Run tests without coverage (faster)
make quick

# Run specific test file
make test-file FILE=tests/test_sort.py

# Run specific test by name/pattern
make test-case K="test_name_pattern"

# Open coverage report in browser
make coverage-open
```

### Code Quality
```bash
# Auto-format code (black + ruff fix)
make format

# Check formatting (CI mode, read-only)
make check-format

# Run linting and type checking
make lint
# or individually:
# ruff check src/ tests/
# mypy src/

# Run full CI pipeline (format check + lint + test)
make ci
```

### Building
```bash
# Build wheel and source distribution
make build

# Clean build artifacts
make clean

# Clean everything including tool caches
make distclean
```

### Running the CLI
```bash
# After installation, the CLI is available as:
cedarmapper ls [PATH] [OPTIONS]

# Examples:
cedarmapper ls .                           # Flat output of current directory
cedarmapper ls --tree                      # Tree output
cedarmapper ls --max-depth 2               # Limit depth
cedarmapper ls --sort -d                   # Sort by date descending
cedarmapper ls --date day                  # Show dates as YYYY-MM-DD
cedarmapper ls --skip-word-count           # Skip word counting for speed
```

## Architecture

### Module Structure
- `src/cedarmapper/cli/main.py` - Click-based CLI entrypoint and argument parsing
- `src/cedarmapper/core/`
  - `model.py` - Data classes (`FileInfo`, `DirInfo`)
  - `walker.py` - Directory traversal with aggregation (size, word count, mtime)
  - `analyzer.py` - File analysis (binary detection via `file` tool, word counting via `wc`)
- `src/cedarmapper/render/`
  - `flat.py` - Flat (list) output renderer
  - `tree.py` - Tree output renderer with indentation
  - `sort.py` - Sorting specification parser and comparator factory

### Key Design Patterns

**Two-Phase Processing:**
1. `walker.walk_directory()` - Recursively traverses entire directory tree, building a nested `DirInfo` structure with aggregated metrics (always descends fully for accurate aggregation)
2. `render_*()` - Flattens the tree into display records, applies `--max-depth` filtering, sorts, and formats output

**Word Counting Strategy:**
- Uses external `file` tool to detect binary files (with null-byte heuristic fallback)
- Uses external `wc` tool for word counting (only on text files)
- Binary files and files without `wc` tool have `word_count=None`
- Aggregation treats `None` as 0 for directory totals

**Sorting System:**
- Sort spec is a string of single-character keys, optionally prefixed with `-` for reverse
- Keys: `w` (word count), `s` (size), `d` (date), `i` (depth), `n` (name), `p` (path)
- Example: `"i-sd"` means sort by depth ascending, then size descending, then date ascending
- **Default behavior:** If `--sort` is not specified, output is sorted by date descending (`-d`)
- Implemented via multi-key comparator using `functools.cmp_to_key`

**Date Formatting:**
- `--date seconds` (default): ISO format `YYYY-MM-DDTHH:MM:SS`
- `--date day`: Date only `YYYY-MM-DD`
- `--date none`: Omit dates entirely

### Testing Approach
- Tests use `run_cli(argv)` function that returns `(exit_code, output_str)` for programmatic assertions
- Heavy use of pytest fixtures for creating temporary directory structures
- Sort tests validate multi-key sorting logic with various combinations
- Integration tests verify end-to-end CLI behavior

## Important Notes

### Git Operations
**CRITICAL: Use `hug` instead of `git` for ALL Git operations.** See global CLAUDE.md for detailed instructions.

### Dependency on External Tools
The analyzer relies on Unix tools `file` and `wc`. If unavailable:
- Binary detection falls back to null-byte heuristic
- Word count will be `None` for all text files

### Python Version
Requires Python ≥3.12 (uses modern type annotations like `str | None`)

### Code Style
- Line length: 100 characters
- Formatter: Black
- Linter: Ruff with pyupgrade, isort, flake8-bugbear
- Type checking: MyPy (not strict, but checks typed definitions)
