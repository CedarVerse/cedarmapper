# JSON Output Support for CedarMapper

## Overview

This document outlines the design and implementation plan for adding JSON output support to CedarMapper, a CLI tool for generating repository structure overviews.

## Current Architecture Analysis

### Data Flow
1. **Walker** (`walker.py`): Recursively traverses directory tree, building nested `DirInfo` structure
2. **Renderers** (`flat.py`, `tree.py`):
   - Flatten the tree into display rows
   - Apply sorting and max-depth filtering
   - Format into human-readable text output

### Key Data Structures
- `FileInfo`: Contains `path`, `size_bytes`, `word_count` (int | None), `mtime`, `error`
- `DirInfo`: Contains `path`, `size_bytes`, `word_count`, `mtime`, `children` (list), `error`

## Proposed JSON Output Format

### Structure: Nested Tree (preserves hierarchy)

```json
{
  "name": "directory-name",
  "type": "directory",
  "path": "/absolute/path",
  "size_bytes": 1024,
  "word_count": 100,
  "mtime": "2025-11-27T10:30:00",
  "children": [
    {
      "name": "file.txt",
      "type": "file",
      "path": "/absolute/path/file.txt",
      "size_bytes": 512,
      "word_count": 50,
      "mtime": "2025-11-27T10:30:00",
      "error": null
    },
    {
      "name": "subdir",
      "type": "directory",
      "path": "/absolute/path/subdir",
      "size_bytes": 512,
      "word_count": 50,
      "mtime": "2025-11-27T10:30:00",
      "children": [...]
    }
  ],
  "error": null
}
```

### Schema Details

**Common Fields (File & Directory):**
- `name` (string): Filename or directory name (without path)
- `type` (string): "file" or "directory"
- `path` (string): Absolute path to the item
- `size_bytes` (integer): File/directory size in bytes
- `word_count` (integer | null): Word count (null for binary files or if unavailable)
- `mtime` (string | null): ISO 8601 timestamp (null if date_mode="none")
- `error` (string | null): Error message if access failed, else null

**Directory-Specific Fields:**
- `children` (array): Array of file/directory objects (empty for empty directories)

## Implementation Plan

### 1. Create JSON Renderer Module
**File**: `src/cedarmapper/render/json.py`

**Function Signature:**
```python
def render_json(
    root: DirInfo,
    max_depth: int = 0,
    *,
    date_mode: str = "seconds",
    sort_spec: str | None = None
) -> str:
    """
    Render directory tree as JSON.

    Args:
        root: Root DirInfo object from walker
        max_depth: Maximum depth to include (0=root only)
        date_mode: 'seconds' | 'day' | 'none'
        sort_spec: Sort specification string (e.g., 'wi-sd')

    Returns:
        JSON string with indent=2
    """
```

**Implementation Notes:**
- Use `json.dumps()` with `indent=2` for human-readable output
- Reuse sorting logic from `sort.py` (import `make_comparator`, `parse_sort_spec`)
- Recursively build dict structure from DirInfo/FileInfo objects
- Apply max_depth filtering by not including children beyond depth limit
- Apply sorting to children at each level
- Handle date formatting based on date_mode (omit mtime field if mode="none")

### 2. Update CLI Integration
**File**: `src/cedarmapper/cli/main.py`

**Changes:**
1. Add `json` flag to `run_cli()` function signature
   - Parse `--json` flag from argv
   - Default: `json = False`

2. Add `json` parameter to `cli()` Click command
   - Add `@click.option('--json', is_flag=True, default=False, ...)`

3. Add validation logic
   - Mutually exclusive: `--json` cannot be used with `--tree` or `--numbered-indent`
   - Return error if incompatible flags combined

4. Rendering phase logic:
   ```python
   if json:
       out = render_json(dirinfo, max_depth=max_depth, date_mode=date_mode, sort_spec=sort_spec)
   elif tree:
       out = render_tree(...)
   else:
       out = render_flat(...)
   ```

5. Import `render_json` from `cedarmapper.render.json`

### 3. Sorting and Filtering Behavior

**Max-Depth:**
- Recursively filter children during dict construction
- A node at depth D won't have children if max_depth < D+1
- Example: max_depth=1 means root + immediate children only

**Sorting:**
- Apply same comparator logic to children at each directory level
- Default behavior (no --sort): sort by name alphabetically (consistent, deterministic)
- User-specified sort: respects w/s/d/i/n/p keys with optional reverse (-prefix)

**Date Formatting:**
- `date_mode="seconds"`: Include mtime as ISO 8601 with time (e.g., "2025-11-27T10:30:00")
- `date_mode="day"`: Include mtime as ISO date only (e.g., "2025-11-27")
- `date_mode="none"`: Omit mtime field entirely (set to null or exclude)

### 4. Testing Strategy

**Test File**: `tests/test_json.py` (new) or extend `tests/test_render.py`

**Test Cases:**
1. Basic JSON structure
   - Single file
   - Single directory with files
   - Nested directories

2. Max-depth filtering
   - max_depth=0 (root only)
   - max_depth=1 (root + children)
   - max_depth=2 (root + children + grandchildren)

3. Sorting
   - Default sorting (by name)
   - Sort by word count (`-w`)
   - Sort by size (`s`)
   - Sort by date (`-d`)
   - Multi-key sorting (`i-sd`)

4. Date formatting
   - date_mode="seconds" (include timestamps)
   - date_mode="day" (date only)
   - date_mode="none" (no timestamps)

5. Edge cases
   - Binary files (word_count=null)
   - Files with permission errors (error field populated)
   - Empty directories (children=[])
   - Symlinks and special files

6. CLI flag validation
   - `--json` with `--tree` → error
   - `--json` with `--numbered-indent` → error
   - `--json` with `--sort` → works
   - `--json` with `--max-depth` → works

7. JSON validity
   - Output is valid JSON
   - Parseable with json.loads()
   - Round-trip: JSON → parse → verify structure

## Edge Cases and Considerations

### Binary Files
- `word_count` field will be `null` in JSON
- Aggregated word_count for parent directory treats null as 0

### Permission Errors
- FileInfo/DirInfo with `error` field set to error message string
- Include `error` field in JSON output for transparency

### Empty Directories
- `children` array is empty `[]`
- Still included in output if within max_depth

### Date Formatting Edge Cases
- If date_mode="none", should mtime field be:
  - Option A: Omitted entirely
  - Option B: Set to null
  - Recommendation: Option B for consistency (all expected fields always present)

### Sorting in Nested Structure
- Sorting applies to children of each directory independently
- Root-level items sorted separately from nested items
- This differs from flat view which sorts all items globally

## Implementation Checklist

- [ ] Create `src/cedarmapper/render/json.py` with `render_json()` function
- [ ] Implement recursive dict building from DirInfo/FileInfo
- [ ] Implement max_depth filtering in recursive function
- [ ] Implement sorting of children using existing comparator logic
- [ ] Handle date_mode formatting (seconds/day/none)
- [ ] Handle null values (word_count for binary files)
- [ ] Handle error fields
- [ ] Update `src/cedarmapper/cli/main.py` to add `--json` flag
- [ ] Add CLI flag parsing logic
- [ ] Add validation for mutually exclusive flags
- [ ] Add rendering logic for JSON output
- [ ] Write comprehensive tests in `tests/test_json.py`
- [ ] Test CLI integration end-to-end
- [ ] Test JSON validity and structure
- [ ] Test edge cases (binary files, errors, empty dirs)
- [ ] Verify all sorting combinations work
- [ ] Verify all date_mode options work
- [ ] Run full test suite to ensure no regressions
- [ ] Update CLI help text to document `--json` option

## Example Output

### Simple Directory Structure

Input directory:
```
myproject/
├── README.md (50 words, 1024 bytes)
├── src/
│   ├── main.py (100 words, 2048 bytes)
│   └── utils.py (75 words, 1500 bytes)
└── tests/
    └── test_main.py (120 words, 2400 bytes)
```

JSON Output (max_depth=2, sort by name):
```json
{
  "name": "myproject",
  "type": "directory",
  "path": "/absolute/path/to/myproject",
  "size_bytes": 7472,
  "word_count": 345,
  "mtime": "2025-11-27T10:30:00",
  "children": [
    {
      "name": "README.md",
      "type": "file",
      "path": "/absolute/path/to/myproject/README.md",
      "size_bytes": 1024,
      "word_count": 50,
      "mtime": "2025-11-27T10:30:00",
      "error": null
    },
    {
      "name": "src",
      "type": "directory",
      "path": "/absolute/path/to/myproject/src",
      "size_bytes": 3548,
      "word_count": 175,
      "mtime": "2025-11-27T10:30:00",
      "children": [
        {
          "name": "main.py",
          "type": "file",
          "path": "/absolute/path/to/myproject/src/main.py",
          "size_bytes": 2048,
          "word_count": 100,
          "mtime": "2025-11-27T10:30:00",
          "error": null
        },
        {
          "name": "utils.py",
          "type": "file",
          "path": "/absolute/path/to/myproject/src/utils.py",
          "size_bytes": 1500,
          "word_count": 75,
          "mtime": "2025-11-27T10:30:00",
          "error": null
        }
      ],
      "error": null
    },
    {
      "name": "tests",
      "type": "directory",
      "path": "/absolute/path/to/myproject/tests",
      "size_bytes": 2400,
      "word_count": 120,
      "mtime": "2025-11-27T10:30:00",
      "children": [
        {
          "name": "test_main.py",
          "type": "file",
          "path": "/absolute/path/to/myproject/tests/test_main.py",
          "size_bytes": 2400,
          "word_count": 120,
          "mtime": "2025-11-27T10:30:00",
          "error": null
        }
      ],
      "error": null
    }
  ],
  "error": null
}
```

## Notes for Implementation

1. **Reuse Existing Code**: Leverage the sorting comparator from `sort.py` rather than duplicating logic
2. **Consistent Behavior**: JSON output should respect the same sorting and filtering logic as flat/tree renderers
3. **Error Handling**: Preserve error information in output for transparency
4. **Performance**: JSON generation is straightforward dict building; no performance concerns
5. **Testing**: Use `json.loads()` to validate output is valid JSON; compare parsed structures in tests
