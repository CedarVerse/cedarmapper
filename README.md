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
