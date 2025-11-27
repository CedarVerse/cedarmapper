# CedarMapper Enhancement Opportunities

## Overview

This document outlines 17 enhancement opportunities identified during a comprehensive codebase analysis. The project consists of 1,285 lines of production code and 26 integration tests across a well-architected CLI tool.

---

## Enhancement Catalog

### 1. Configuration File Support 🔧

**Priority:** Medium | **Effort:** Low | **Impact:** UX Improvement

Currently all options must be passed via CLI flags. A `.cedarmapperrc` or `cedarmapper.toml` config file would:
- Save frequently-used flag combinations (e.g., `--tree --max-depth 3 --sort -d`)
- Allow project-level defaults
- Reduce CLI verbosity for complex queries

**Implementation Details:**
- Add `load_config()` function in CLI module to check for config file
- Merge configuration with CLI args (CLI args take precedence)
- Support both INI and TOML formats
- Config file search: current directory → parent directories → home directory
- Example config:
  ```toml
  [cedarmapper]
  tree = true
  max_depth = 3
  sort = "-d"
  skip_word_count = false
  ```

**Testing:**
- Test config file loading from various locations
- Test CLI args override config file values
- Test missing/malformed config files

---

### 2. Filtering by File Pattern 📝

**Priority:** Medium | **Effort:** Medium | **Impact:** Functionality

Add `--include` and `--exclude` patterns to filter what gets displayed/analyzed:

```bash
cedarmapper ls . --include "*.py" --include "*.md"      # Only show Python and Markdown
cedarmapper ls . --exclude "__pycache__" --exclude ".git"
```

Useful for:
- Analyzing only source code (skip build artifacts)
- Focusing on specific file types
- Reducing output clutter
- LLM analysis of specific components

**Implementation Details:**
- Add pattern matching in `walker.py` during traversal
- Support glob patterns (`*.py`, `src/**/*.ts`)
- Support gitignore-style patterns (`!important/`)
- Create `FileFilter` class to encapsulate matching logic
- Apply filters at traversal time (early exit) for performance

**Testing:**
- Test various glob patterns
- Test include + exclude combinations
- Test edge cases (empty results, conflicting patterns)

---

### 3. JSON/YAML Output Format 📊

**Priority:** High | **Effort:** Medium | **Impact:** Integration

Currently only human-readable text output is available. JSON/YAML would enable:
- Programmatic processing (piping to other tools)
- Integration with LLM APIs for structured analysis
- Web dashboard visualizations
- Further processing with `jq`, `yq`, or other CLI tools

```bash
cedarmapper ls . --format json | jq '.children[] | select(.size_bytes > 1000000)'
cedarmapper ls . --format yaml | yq '.children | sort_by(.size_bytes) | reverse'
```

**Implementation Details:**
- Add new renderers:
  - `src/cedarmapper/render/json.py` - JSON serialization
  - `src/cedarmapper/render/yaml.py` - YAML serialization
- Extend CLI with `--format {text|json|yaml}` option
- Reuse existing `DirInfo`/`FileInfo` data models for serialization
- JSON schema:
  ```json
  {
    "path": ".",
    "size_bytes": 1000000,
    "word_count": 5000,
    "mtime": "2025-11-27T10:30:45",
    "children": [...]
  }
  ```

**Testing:**
- Validate JSON/YAML schema consistency
- Test with complex directory structures
- Test with special characters in file names

---

### 4. Size Filtering 📏

**Priority:** Low | **Effort:** Low | **Impact:** Focused Analysis

Add `--min-size` and `--max-size` to show only files/dirs within size range:

```bash
cedarmapper ls . --min-size 1M --max-size 10M   # Show files 1-10 MB
cedarmapper ls . --min-words 10000              # Show files with 10k+ words
```

Useful for:
- Finding "bloated" directories
- Focusing analysis on substantial files
- Identifying anomalies in repo structure

**Implementation Details:**
- Add filter flags to CLI parser
- Support size units: B, KB, MB, GB (case-insensitive)
- Apply filters during rendering phase (post-traversal)
- Create `SizeFilter` class for reusability

**Testing:**
- Test unit parsing (1M, 1024KB, etc.)
- Test edge cases (0 bytes, fractional sizes)
- Test filtering logic

---

### 5. Parallel Directory Traversal ⚡

**Priority:** Medium | **Effort:** High | **Impact:** Performance

Current traversal is sequential. For very large repositories (100k+ files), could add:
- `ThreadPoolExecutor` for parallel `get_file_info()` calls
- `--parallel N` flag to control thread count (default: CPU count)
- Thread-safe inode set for cycle detection with `threading.Lock`

**Trade-offs:**
- ✅ Faster on large repos (2-4x speedup)
- ❌ More complex code
- ❌ GIL contention (Python limitation)
- ⚠️ Consider `ProcessPoolExecutor` for I/O-heavy analysis

**Implementation Details:**
- Refactor `walker.py` to use `ThreadPoolExecutor`
- Implement thread-safe inode tracking with `threading.RLock`
- Add `--parallel N` flag (0 = auto-detect CPU count)
- Benchmark before/after on large repos

**Testing:**
- Verify correctness with various thread counts
- Test cycle detection with multiple threads
- Benchmark performance improvements

---

### 6. Cumulative Size Totals 💾

**Priority:** Low | **Effort:** Low | **Impact:** UX**

Currently shows aggregated counts at each dir level. Could add:
- `--show-cumulative` to display running total percentage
- Visual bar chart indicators for relative sizes

```
     1234  123456789  2025-01-15T10:30:45  src/
      456  123456789   45% ████████████░░░░░  src/core/
      200  123456789   21% ██████░░░░░░░░░░░░  src/render/
```

**Implementation Details:**
- Calculate running total during rendering
- Generate visual bar using Unicode block characters
- Add `--show-percentages` and `--show-bars` flags
- Configurable bar width via CLI

**Testing:**
- Verify percentage calculations
- Test bar rendering with various terminal widths

---

### 7. Ignore Common Patterns by Default 🚫

**Priority:** Medium | **Effort:** Low | **Impact:** UX**

Many repos have standard "ignore" directories. Could add:
- `--respect-gitignore` to read `.gitignore` and exclude those paths
- `--skip-defaults` to skip `.git`, `node_modules`, `.venv`, `.tox`, `__pycache__`, etc. by default

**Implementation Details:**
- Parse `.gitignore` using `pathspec` library or simple regex
- Build filter list at traversal start
- Apply during `walker.py` traversal (early exit)
- Document default patterns

**Testing:**
- Test `.gitignore` parsing with various patterns
- Test default pattern exclusion
- Test override behavior (forced inclusion)

---

### 8. Export/Report Generation 📄

**Priority:** Low | **Effort:** Medium | **Impact:** Integration**

Generate markdown/HTML reports for sharing analysis:

```bash
cedarmapper ls . --report markdown > report.md
cedarmapper ls . --report html > report.html
```

Could include:
- Directory tree visualization
- File statistics summary
- Word count breakdown by file type
- Size distribution charts
- Timestamp metadata

**Implementation Details:**
- Add report generators:
  - `src/cedarmapper/render/markdown.py`
  - `src/cedarmapper/render/html.py`
- Include CSS for HTML styling
- Generate summary statistics
- Add `--report {text|markdown|html}` CLI option

**Testing:**
- Validate markdown/HTML syntax
- Test with large directory structures
- Verify chart rendering

---

### 9. Enhanced Error Handling & Reporting 🛡️

**Priority:** Low | **Effort:** Low | **Impact:** Robustness**

Current error handling is good, but could improve:
- `--skip-errors` flag to ignore permission errors and continue gracefully
- `--error-report FILE` to log all errors to a file (useful for large scans)
- Better display of which files were skipped/failed
- Summary of errors at end of scan

**Implementation Details:**
- Add error tracking during traversal
- Collect error statistics
- Output error summary with counts
- Optional error log file writing

**Testing:**
- Test with permission-denied scenarios
- Test error log file generation
- Verify error counting accuracy

---

### 10. Incremental/Cache Support 💾

**Priority:** Low | **Effort:** High | **Impact:** Performance**

For repeated analysis on slowly-changing repos:
- Cache directory metadata (size, mtime, word count)
- `--cache-dir` to store `.cedarmapper-cache` (JSON format)
- Invalidate cache when files change (mtime-based)
- `--no-cache` to skip cache usage

**Trade-offs:**
- ✅ Huge speedup for repeated queries (10-100x for large repos)
- ❌ Complexity, stale data risk
- ⚠️ Must handle cache invalidation carefully

**Implementation Details:**
- Create cache manager class
- Store cache as JSON with file mtimes
- Check cache validity before walking
- Fallback to full scan if cache invalid
- Add `--cache-dir` and `--no-cache` flags

**Testing:**
- Verify cache correctness
- Test cache invalidation on file changes
- Benchmark cache performance

---

### 11. Improved Tree Rendering Options 🌳

**Priority:** Low | **Effort:** Low | **Impact:** UX**

Current tree is good, but could add:
- `--no-borders` to remove box-drawing characters (for terminals with encoding issues)
- `--expand-dirs-only` to collapse files, show only directory tree
- `--highlight-pattern REGEX` to colorize matching paths
- `--compact` for minimal whitespace

**Implementation Details:**
- Add rendering options to `tree.py`
- Support ANSI color codes for highlighting
- Create alternative branch characters for `--no-borders`
- Implement pattern matching with regex

**Testing:**
- Test rendering with various options
- Verify ANSI color output
- Test pattern matching logic

---

### 12. Language-Aware Word Counting 🔤

**Priority:** Low | **Effort:** Medium | **Impact:** Accuracy**

Currently uses simple `wc -w` (space-separated words). Could:
- Skip comments/docstrings for source code
- Count only meaningful tokens (not punctuation)
- Language detection per file type
- Aggregate by language

**Trade-off:**
- ✅ More accurate metrics
- ❌ Slower analysis
- ⚠️ Language detection complexity

**Implementation Details:**
- Detect language from file extension
- Use language-specific comment patterns
- Optional deep analysis with `--language-aware` flag
- Cache language detection results

**Testing:**
- Verify comment detection for various languages
- Compare with `wc` baseline
- Test edge cases (polyglot files, comments in strings)

---

### 13. Summary Statistics 📈

**Priority:** Low | **Effort:** Low | **Impact:** UX**

Add `--summary` to show aggregated stats:

```
Total files: 1,234
Total directories: 456
Total size: 2.3 GB
Total words: 5.6M
Largest file: src/data.bin (456 MB)
Most recent: src/app.py (2025-11-27T10:30:45)
File type breakdown:
  .py: 234 files, 1.2M words
  .md: 45 files, 200K words
  .json: 123 files, 50K words
```

**Implementation Details:**
- Add `--summary` flag to CLI
- Compute statistics during/after rendering
- Group by file extension
- Format output with alignment

**Testing:**
- Verify statistic calculations
- Test grouping by file type
- Test formatting with large numbers

---

### 14. Refactor Manual CLI Parsing ♻️

**Priority:** Medium | **Effort:** Low | **Impact:** Maintainability**

The `run_cli()` function (main.py:34-66) manually parses arguments. While functional, Click already handles this:

**Current Approach:**
- Manual loop + fallback for testing
- Duplicates Click's argument handling
- Hard to maintain, prone to inconsistencies

**Better Approach:**
- Use Click's testing utilities (`CliRunner`)
- Remove manual parsing in `run_cli()`
- Rely on Click's validation and error handling
- Simplify test infrastructure

**Implementation Details:**
- Refactor tests to use `CliRunner` from Click
- Remove manual parsing from `run_cli()`
- Update test suite to use Click's testing utilities
- Maintain backward compatibility with existing test code

**Testing:**
- Verify all tests pass with new approach
- Ensure error messages are consistent
- Test edge cases (missing args, invalid values)

---

### 15. Support for Excluding by .gitignore 📋

**Priority:** High | **Effort:** Medium | **Impact:** UX**

Automatically respect `.gitignore` patterns (like `git` CLI does):

```bash
cedarmapper ls . --respect-gitignore   # Auto-exclude .gitignore entries
```

Would dramatically reduce noise for projects with large `node_modules`, `.venv`, etc.

**Implementation Details:**
- Parse `.gitignore` files in directory tree
- Use `pathspec` library for pattern matching
- Walk up directory tree to find `.gitignore` files
- Apply patterns during traversal
- Support `.cedarmapperignore` for tool-specific patterns
- Document interaction with `--include`/`--exclude`

**Testing:**
- Test `.gitignore` parsing
- Test pattern matching (negation, wildcards)
- Test multiple `.gitignore` files
- Test override behavior

---

### 16. Progress Indicator for Large Repos 🔄

**Priority:** Low | **Effort:** Low | **Impact:** UX**

For large directory traversals, showing progress would improve UX:

```bash
cedarmapper ls . --progress
# Scanning... [████████░░░░░░░░░░] 45% (12,345 files)
```

**Implementation Details:**
- Use `tqdm` library or simple file counter
- Output to stderr (not stdout) for pipeline compatibility
- Add `--progress` flag
- Track files processed during traversal
- Estimate total files early (approximate)

**Testing:**
- Test progress output format
- Verify stderr output
- Test with various repo sizes

---

### 17. Configurable Column Widths 📏

**Priority:** Very Low | **Effort:** Low | **Impact:** Minor**

Hard-coded column alignment (flat.py:118-122) could be configurable for:
- Different terminal widths
- User preference (compact vs. spacious)
- Accessibility (wide columns for readability)

**Implementation Details:**
- Add CLI flags for column width configuration
- Create formatter class for flexible column handling
- Support `--column-width` or `--compact` flag
- Auto-detect terminal width (optional)

**Testing:**
- Test column alignment with various widths
- Test terminal width detection
- Verify output formatting

---

## Implementation Priority Matrix

### Quick Wins (Highest ROI)

1. **JSON Output**
   - Effort: Medium | Value: High
   - Enables programmatic processing and LLM integration
   - Foundation for future output formats

2. **.gitignore Support**
   - Effort: Medium | Value: High
   - Reduces noise for real-world projects
   - Expected by most developers

3. **Configuration File Support**
   - Effort: Low | Value: Medium
   - Improves usability for repeated analysis
   - Quick to implement

4. **File Pattern Filtering**
   - Effort: Medium | Value: Medium
   - Enables focused analysis
   - Complements .gitignore support

### High-Impact Medium-Effort

5. **Summary Statistics**
   - Effort: Low | Value: Medium
   - Provides useful overview
   - Easy to implement

6. **CLI Parsing Refactor**
   - Effort: Low | Value: Medium (technical debt)
   - Improves code maintainability
   - No user-facing changes

### Nice-to-Have Features

7. **Parallel Traversal** - Performance optimization for large repos
8. **Export/Report Generation** - Publishing capabilities
9. **Size Filtering** - Analysis refinement
10. **Progress Indicator** - UX improvement
11. **Enhanced Error Reporting** - Robustness

---

## Testing Strategy

All enhancements should include:

1. **Unit Tests** - Individual component functionality
2. **Integration Tests** - CLI end-to-end behavior
3. **Edge Case Tests** - Boundary conditions, error scenarios
4. **Performance Tests** - For changes affecting traversal/parsing
5. **Documentation Tests** - Example commands should work

Maintain existing coverage target (100% for core modules).

---

## Backward Compatibility

All enhancements should:
- Be **opt-in** via CLI flags (no behavior changes by default)
- **Not break** existing output formats (text remains default)
- **Maintain** existing command-line interface
- **Document** new features thoroughly

---

## Documentation Updates

Each enhancement requires:
- CLI help text (`--help`)
- README.md examples
- CLAUDE.md project notes
- Changelog entry

---

## Metrics for Success

Enhancement implementation should be measured by:
- ✅ All tests pass (unit + integration)
- ✅ Code coverage maintained/improved
- ✅ Type checking (mypy) passes
- ✅ Code formatting (black + ruff) compliant
- ✅ Documentation complete
- ✅ Performance impact acceptable

---

## References

- **Codebase Size:** 1,285 lines of code + 26 integration tests
- **Architecture:** src/ layout with separate CLI, Core, Render modules
- **Tech Stack:** Python 3.12+, Click, pytest
- **Quality Tools:** Black, Ruff, MyPy, pytest-cov
- **CI/CD:** GitHub Actions with Makefile targets

---

**Last Updated:** 2025-11-27
**Analysis By:** Claude Code
