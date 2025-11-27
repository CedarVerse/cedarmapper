# CedarMapper

A tool to help LLMs get overviews of large repositories at desired granularity levels.

## Features

- Analyze repository structure at configurable detail levels
- Generate concise overviews for LLM consumption
- Support for multiple programming languages

## Installation

### Development

```bash
pip install -e ".[dev]"
```

### From source

```bash
pip install .
```

## Usage

CedarMapper provides a sub-command interface for analyzing repository structure.

### Basic Usage

```bash
cedarmapper ls [PATH] [OPTIONS]
```

### Examples

```bash
# Basic analysis of current directory
cedarmapper ls .

# Tree view with human-friendly nesting
cedarmapper ls . --tree

# Limit analysis depth
cedarmapper ls --max-depth 2

# Sort by word count descending
cedarmapper ls --sort -w

# Show dates in day format (YYYY-MM-DD)
cedarmapper ls --date-format day

# Skip date display entirely
cedarmapper ls --skip-date

# Skip word counting for faster analysis
cedarmapper ls --skip-word-count

# Tree-only output (paths only)
cedarmapper ls --tree-only

# Short output with word counts and paths
cedarmapper ls --short

# Tree-only with date re-added
cedarmapper ls --tree-only --date-format day

# Use short aliases
cedarmapper ls -t -n  # equivalent to --tree --numbered-indent

# Follow symbolic links during traversal
cedarmapper ls --follow-symlinks

# Combine multiple options
cedarmapper ls src/ --tree --max-depth 3 --sort -s
```

### Options

- `--max-depth, -d` - Display max depth: 0=root only, 1=root+children, etc.
- `--tree` - Show tree-like nested output (human-friendly)
- `--tree-only, -T` - Show only path column (tree-only mode)
- `-t` - Alias for `--tree`
- `-n` - Alias for `--numbered-indent`
- `--follow-symlinks` - Follow symbolic links during traversal
- `--skip-word-count` - Skip word counting for speed
- `--show-word-count` - Show word count column (overrides `--skip-word-count`)
- `--short, -S` - Alias for `--tree-only --show-word-count`
- `--date-format` - Date format: 'seconds' (default) or 'day'
- `--skip-date` - Skip date display entirely
- `--numbered-indent` - Show depth as number prefix (tree only)
- `--sort` - Sort specification using keys: w=word count, s=size, d=date, i=depth, n=name, p=path

### Sort Examples

```bash
# Sort by word count descending
cedarmapper ls --sort -w

# Sort by size ascending, then name descending
cedarmapper ls --sort "s-n"

# Complex sort: depth ascending, size descending, date ascending
cedarmapper ls --sort "i-sd"
```

## Development

### Setup

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -e ".[dev]"
```

### Running Tests

```bash
pytest
```

### Code Quality

Format code with black and ruff:

```bash
black src/ tests/
ruff check --fix src/ tests/
```

Run type checking:

```bash
mypy src/
```

### Full Test Suite

```bash
pytest --cov
```

## License

Apache License 2.0 - See [LICENSE](LICENSE) file for details
