# CedarMapper Tree-Sitter Function Analysis Implementation Plan

## Overview

This plan details the implementation of tree-sitter based function analysis commands for CedarMapper, specifically designed to help LLMs better understand codebase structure through function definitions, call sites, and relationships.

## User Requirements Analysis

**Primary Use Case:** LLM code understanding - Help LLMs comprehend codebase structure for better code generation and analysis
**Output Scope:** Flexible - Support function definitions, callsites, and relationships as user prefers
**Language Strategy:** Python-first using tree-sitter-languages, with extensible architecture for future languages

## Architecture Integration

### Current CedarMapper Patterns to Preserve
- **Two-phase processing**: Walker collects data → Renderer formats output
- **Clean separation**: CLI → Core (models/walker/analyzer) → Render (flat/tree/sort)
- **Click-based CLI**: Group commands with rich flag handling
- **DisplayConfig**: Centralized configuration for output formatting
- **Multi-key sorting**: Flexible comparator system with spec strings like `"i-sd"`

## Implementation Plan

### Phase 1: Core Infrastructure & Models

#### 1.1 New Data Models
**File:** `src/cedarmapper/core/function_model.py`

```python
@dataclass
class FunctionInfo:
    """Represents a function definition with metadata."""
    name: str
    file_path: Path
    line_number: int
    function_type: str  # 'function', 'method', 'async_function'
    parameters: list[str]
    return_type: str | None
    docstring: str | None
    visibility: str  # 'public', 'private', 'protected'
    is_exported: bool
    decorators: list[str]

@dataclass
class CallSite:
    """Represents a function call site."""
    caller_function: str
    caller_file: Path
    caller_line: int
    callee_name: str
    call_type: str  # 'direct', 'method', 'attribute', 'imported'
    module_context: str | None

@dataclass
class FileFunctionAnalysis:
    """Function analysis results for a single file."""
    file_path: Path
    functions: list[FunctionInfo]
    call_sites: list[CallSite]
    imports: dict[str, str]
    classes: list[str]
    error: str | None = None

@dataclass
class CodebaseFunctionSummary:
    """Aggregated function analysis across codebase."""
    files: dict[Path, FileFunctionAnalysis]
    total_functions: int
    total_call_sites: int
    languages_detected: set[str]
```

#### 1.2 Tree-Sitter Infrastructure
**File:** `src/cedarmapper/core/tree_sitter_utils.py`

```python
class TreeSitterAnalyzer:
    """Base class for language-specific tree-sitter analyzers."""

    def get_parser(self) -> Parser
    def get_queries(self) -> dict[str, Query]
    def analyze_file(self, path: Path) -> FileFunctionAnalysis

class PythonAnalyzer(TreeSitterAnalyzer):
    """Python-specific tree-sitter analyzer with queries for functions, calls, imports."""

    FUNCTION_DEF_QUERY = """
    (function_definition
      name: (identifier) @func_name
      parameters: (parameters) @params
      return_type: (type) @return_type
      body: (block) @body)
    """

    CALL_QUERY = """
    (call
      function: (identifier) @func_name)
    """
```

### Phase 2: Function Walker & Analyzer

#### 2.1 Function Walker
**File:** `src/cedarmapper/core/function_walker.py`

```python
def walk_codebase_functions(
    root: Path,
    language_filter: set[str] | None = None,
    follow_symlinks: bool = False,
    max_depth: int = 0,
) -> CodebaseFunctionSummary:
    """Walk codebase and analyze functions using tree-sitter."""
```

#### 2.2 Function Analyzer
**File:** `src/cedarmapper/core/function_analyzer.py`

```python
class FunctionAnalyzer:
    """High-level interface for function analysis."""

    def __init__(self, languages: set[str] = None):
        self.languages = languages or {"python"}
        self.analyzers = {"python": PythonAnalyzer()}

    def analyze_codebase(self, root: Path, **kwargs) -> CodebaseFunctionSummary:
        """Analyze entire codebase for functions and call sites."""
```

### Phase 3: CLI Commands

#### 3.1 Enhanced CLI Structure
**File:** `src/cedarmapper/cli/main.py` - Modify existing group structure:

```python
@click.group()
def cli() -> None:
    """CedarMapper - LLM Repository Analysis Tool"""
    pass

# Keep existing 'ls' command unchanged
@cli.command()
@click.argument("path", default=".")
def ls(path: str, **kwargs) -> None:
    """List repository contents with analysis for LLM consumption."""
    # Existing implementation - no changes

# New function analysis commands
@cli.command()
@click.argument("path", default=".")
@click.option("--language", multiple=True, help="Languages to analyze (python, javascript, etc.)")
@click.option("--output-format", default="table", type=click.Choice(["table", "tree", "json"]))
@click.option("--include-calls", is_flag=True, help="Include call site analysis")
@click.option("--include-docstrings", is_flag=True, help="Include function docstrings")
@click.option("--filter-exported", is_flag=True, help="Only show exported/public functions")
@click.option("--max-depth", type=int, default=0, help="Directory traversal depth limit")
@click.option("--sort", help="Sort specification (e.g., 'f-ld' for function name, line desc, date asc)")
def functions(path: str, **kwargs) -> None:
    """Analyze function definitions across codebase."""
    pass

@cli.command()
@click.argument("path", default=".")
@click.option("--function-name", help="Analyze calls to specific function")
@click.option("--from-function", help="Analyze calls from specific function")
@click.option("--max-depth", type=int, default=0)
def calls(path: str, **kwargs) -> None:
    """Analyze function call relationships."""
    pass
```

### Phase 4: Rendering System

#### 4.1 Function Display Configuration
**File:** `src/cedarmapper/render/function_utils.py`

```python
@dataclass
class FunctionDisplayConfig:
    """Configuration for function analysis output."""
    output_format: str = "table"
    include_docstrings: bool = False
    include_call_sites: bool = False
    include_parameters: bool = True
    include_return_types: bool = True
    filter_exported_only: bool = False
    sort_spec: str | None = None
    max_depth: int = 0
    language_filter: set[str] = field(default_factory=set)
```

#### 4.2 Function Renderers
**File:** `src/cedarmapper/render/function_renderers.py`

```python
def render_functions_table(summary: CodebaseFunctionSummary, config: FunctionDisplayConfig) -> str:
    """Render function analysis as table format."""

def render_functions_tree(summary: CodebaseFunctionSummary, config: FunctionDisplayConfig) -> str:
    """Render function analysis as tree format grouped by directory."""

def render_functions_json(summary: CodebaseFunctionSummary, config: FunctionDisplayConfig) -> str:
    """Render function analysis as JSON."""
```

#### 4.3 Extended Sorting System
**File:** `src/cedarmapper/render/sort.py` - Extend existing sort system:

New sort keys for function analysis:
- `f` = function name
- `l` = line number
- `p` = parameter count
- `t` = function type (function/method/class)
- `e` = exported status

Example sort specs:
- `"f"` = sort by function name ascending
- `"l-f"` = sort by line descending, then function name ascending
- `"e-tp"` = exported status desc, type asc, parameter count asc

### Phase 5: Dependencies & Testing

#### 5.1 Dependencies
**File:** `pyproject.toml`

```toml
dependencies = [
    "click>=8.0.0",
    "tree-sitter>=0.20.0",
    "tree-sitter-languages>=1.8.0",
]

dev = [
    # Existing dependencies...
    "tree-sitter-python>=0.20.0",
]
```

#### 5.2 Testing Strategy
- Unit tests for each new component (`test_function_model.py`, `test_tree_sitter_utils.py`)
- Integration tests for CLI commands (`test_function_cli.py`)
- Test fixtures with various Python function patterns
- Performance tests for large codebases

## User Interface Examples

### Basic Function Listing
```bash
cedarmapper functions src/
# Output: Table of all functions with file, line, name, parameters

cedarmapper functions src/ --output-format tree
# Output: Tree view grouped by directory
```

### Advanced Analysis
```bash
cedarmapper functions src/ --include-calls --include-docstrings
# Output: Functions with their call sites and docstrings

cedarmapper functions src/ --filter-exported --sort "f-ld"
# Output: Only exported functions, sorted by name then line desc
```

### Call Relationship Analysis
```bash
cedarmapper calls src/ --function-name "process_data"
# Output: All places where process_data() is called

cedarmapper calls src/ --from-function "main"
# Output: All functions called from main()
```

## Critical Files for Implementation

1. **`src/cedarmapper/core/function_model.py`** - Core data models for function analysis
2. **`src/cedarmapper/core/tree_sitter_utils.py`** - Tree-sitter infrastructure and Python analyzer
3. **`src/cedarmaper/cli/main.py`** - CLI command extensions (functions, calls)
4. **`src/cedarmapper/render/function_renderers.py`** - Output formatting for function data
5. **`src/cedarmapper/core/function_walker.py`** - Codebase traversal with function analysis
6. **`src/cedarmapper/render/sort.py`** - Extend existing sorting for function-specific keys
7. **`pyproject.toml`** - Add tree-sitter dependencies

## Implementation Timeline

**Week 1:** Foundation - Models, tree-sitter infrastructure, Python analyzer
**Week 2:** Core Analysis - Function walker, analyzer interface, basic CLI scaffold
**Week 3:** Rendering & CLI - Complete renderers, display config, sorting, CLI commands
**Week 4:** Polish & Testing - Performance optimization, comprehensive tests, documentation

## Future Extension Points

- **JavaScript/TypeScript Support** - Add new language analyzer
- **Call Graph Visualization** - DOT/Mermaid output formats
- **Cross-file Relationships** - Track function definitions across modules
- **Complexity Metrics** - Cyclomatic complexity, cognitive complexity
- **Import Dependency Analysis** - Module-level dependency mapping

This implementation maintains CedarMapper's clean architectural patterns while adding powerful tree-sitter based function analysis capabilities specifically designed for LLM code understanding.