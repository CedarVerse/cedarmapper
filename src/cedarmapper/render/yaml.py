"""YAML output renderer with front matter and structured data."""

from __future__ import annotations

import functools
from datetime import datetime
from pathlib import Path

import yaml

from cedarmapper.core.model import DirInfo, FileInfo, YAMLHeader, YAMLRecord
from cedarmapper.render.sort import make_comparator, parse_sort_spec


def render_yaml(
    root: DirInfo,
    max_depth: int = 0,
    sort_spec: str | None = None,
) -> str:
    """
    Render directory structure as YAML with front matter.
    Includes metadata, summary statistics, and hierarchical entries.
    """
    # Build front matter header
    header = YAMLHeader(
        command="cedarmapper ls --yaml",  # This could be enhanced to capture actual command
        timestamp=datetime.now(),
        root_path=str(root.path),
        total_files=_calculate_total_files(root),
        total_directories=_calculate_total_directories(root),
        total_bytes=root.size_bytes,
        total_words=root.word_count,
        binary_files=_calculate_binary_files(root),
        text_files=_calculate_text_files(root),
    )

    # Convert tree to YAML records
    records = []
    _convert_to_yaml_records(root, records, max_depth)

    # Apply sorting if specified
    if sort_spec:
        comparator = make_comparator(parse_sort_spec(sort_spec))
        records.sort(key=functools.cmp_to_key(comparator))

    return _format_yaml_with_front_matter(header, records)


def _calculate_total_files(node: DirInfo) -> int:
    """Recursively count all files in the directory tree."""
    count = 0
    for child in node.children:
        if isinstance(child, FileInfo):
            count += 1
        elif isinstance(child, DirInfo):
            count += _calculate_total_files(child)
    return count


def _calculate_total_directories(node: DirInfo) -> int:
    """Recursively count all directories in the directory tree."""
    count = 0
    for child in node.children:
        if isinstance(child, DirInfo):
            count += 1 + _calculate_total_directories(child)
    return count


def _calculate_binary_files(node: DirInfo) -> int:
    """Recursively count all binary files in the directory tree."""
    count = 0
    for child in node.children:
        if isinstance(child, FileInfo):
            if getattr(child, "is_binary", False):
                count += 1
        elif isinstance(child, DirInfo):
            count += _calculate_binary_files(child)
    return count


def _calculate_text_files(node: DirInfo) -> int:
    """Recursively count all text files in the directory tree."""
    count = 0
    for child in node.children:
        if isinstance(child, FileInfo):
            if not getattr(child, "is_binary", True):  # Default to binary if unknown
                count += 1
        elif isinstance(child, DirInfo):
            count += _calculate_text_files(child)
    return count


def _convert_to_yaml_records(
    node: DirInfo | FileInfo,
    records: list[YAMLRecord],
    max_depth: int,
    depth: int = 0,
    root_path: Path | None = None,
) -> None:
    """Recursively convert DirInfo/FileInfo tree to YAML records."""
    if max_depth > 0 and depth >= max_depth:
        return

    if root_path is None:
        root_path = node.path if isinstance(node, DirInfo) else node.path.parent

    if isinstance(node, DirInfo):
        # Use enhanced fields if available, otherwise compute
        file_count = getattr(node, "file_count", 0)
        dir_count = getattr(node, "dir_count", 0)
        avg_words_per_file = getattr(node, "avg_words_per_file", 0)
        avg_size_per_file = getattr(node, "avg_size_per_file", 0)

        record = YAMLRecord(
            name=node.path.name,
            path=str(node.path.relative_to(root_path)) + "/",
            type="dir",
            size_bytes=node.size_bytes,
            word_count=node.word_count,
            mtime=node.mtime.isoformat(),
            depth=depth,
            file_count=file_count,
            dir_count=dir_count,
            avg_words_per_file=avg_words_per_file,
            avg_size_per_file=avg_size_per_file,
            error=node.error,
        )
        records.append(record)

        # Recursively add children
        for child in node.children:
            _convert_to_yaml_records(child, records, max_depth, depth + 1, root_path)

    else:  # FileInfo
        is_binary = getattr(node, "is_binary", False)

        record = YAMLRecord(
            name=node.path.name,
            path=str(node.path.relative_to(root_path)),
            type="file",
            size_bytes=node.size_bytes,
            word_count=node.word_count,
            mtime=node.mtime.isoformat(),
            depth=depth,
            is_binary=is_binary,
            error=node.error,
        )
        records.append(record)


def _format_yaml_with_front_matter(header: YAMLHeader, records: list[YAMLRecord]) -> str:
    """Format with YAML front matter separator (---)."""

    # Build front matter
    front_matter_data = {
        "metadata": {
            "command": header.command,
            "timestamp": header.timestamp.isoformat(),
            "root_path": header.root_path,
        },
        "summary": {
            "total_files": header.total_files,
            "total_directories": header.total_directories,
            "total_bytes": header.total_bytes,
            "total_words": header.total_words,
            "binary_files": header.binary_files,
            "text_files": header.text_files,
        },
    }

    # Build entries
    entries_data = {"entries": []}

    for record in records:
        entry = {
            "name": record.name,
            "path": record.path,
            "type": record.type,
            "size_bytes": record.size_bytes,
            "mtime": record.mtime,
            "depth": record.depth,
        }

        # Add word count only if available
        if record.word_count is not None:
            entry["word_count"] = record.word_count

        # Add directory-specific fields
        if record.type == "dir":
            entry.update(
                {
                    "file_count": record.file_count,
                    "dir_count": record.dir_count,
                    "avg_words_per_file": record.avg_words_per_file,
                    "avg_size_per_file": record.avg_size_per_file,
                }
            )

        # Add file-specific fields
        if record.type == "file":
            entry["is_binary"] = record.is_binary

        # Add error if present
        if record.error:
            entry["error"] = record.error

        entries_data["entries"].append(entry)

    # Format with proper YAML settings
    front_matter_yaml = yaml.dump(
        front_matter_data, default_flow_style=False, indent=2, sort_keys=False
    )

    entries_yaml = yaml.dump(entries_data, default_flow_style=False, indent=2, sort_keys=False)

    return f"---\n{front_matter_yaml}---\n{entries_yaml}"


def render_extracted_yaml(
    extracted_files: list[FileInfo],
    root_path: Path,
    strategy: str,
    criteria,
    include_structure: bool = False,
) -> str:
    """Render extracted file content as YAML with metadata.

    Args:
        extracted_files: List of FileInfo objects with loaded content
        root_path: Root path of the repository
        strategy: Selection strategy used
        criteria: Extraction criteria used
        include_structure: Whether structure analysis was included

    Returns:
        YAML formatted string with front matter and file content
    """
    from datetime import datetime

    # Build enhanced header for extraction
    header_data = {
        "metadata": {
            "command": f"cedarmapper extract --strategy {strategy} --limit {criteria.limit}",
            "timestamp": datetime.now().isoformat(),
            "root_path": str(root_path),
            "extraction_strategy": strategy,
            "selection_limit": criteria.limit,
            "include_structure": include_structure,
            "total_files_extracted": len(extracted_files),
        },
        "repository_structure": {
            "total_files_extracted": len(extracted_files),
            "selection_strategy": strategy,
            "max_content_length": getattr(criteria, "max_content_length", 10000),
            "include_binary_files": getattr(criteria, "include_binary", False),
            "file_patterns": getattr(criteria, "file_patterns", []),
            "total_tokens": sum(f.token_estimate or 0 for f in extracted_files),
        },
    }

    # Build file entries
    entries = []
    for file_info in extracted_files:
        entry = {
            "name": file_info.path.name,
            "path": str(file_info.path.relative_to(root_path)),
            "type": "file",
            "size_bytes": file_info.size_bytes,
            "word_count": file_info.word_count,
            "mtime": file_info.mtime.isoformat(),
            "importance_score": file_info.importance_score,
            "token_estimate": file_info.token_estimate,
            "is_binary": file_info.is_binary,
        }

        # Add structure analysis if available
        if include_structure:
            entry.update(
                {
                    "function_count": file_info.function_count,
                    "class_count": file_info.class_count,
                    "import_count": file_info.import_count,
                }
            )

            # Add detailed structure data
            if hasattr(file_info, "functions") and file_info.functions:
                entry["functions"] = file_info.functions
            if hasattr(file_info, "classes") and file_info.classes:
                entry["classes"] = file_info.classes
            if hasattr(file_info, "imports") and file_info.imports:
                entry["imports"] = file_info.imports

        # Add content if available (typically when structure is requested)
        if hasattr(file_info, "content") and file_info.content:
            entry["content"] = file_info.content
        elif hasattr(file_info, "content_preview") and file_info.content_preview:
            entry["content_preview"] = file_info.content_preview

        # Add error if present
        if file_info.error:
            entry["error"] = file_info.error

        entries.append(entry)

    # Combine header and entries
    data = {
        "metadata": header_data["metadata"],
        "repository_structure": header_data["repository_structure"],
        "content_files": entries,
    }

    # Format as YAML
    return yaml.dump(data, default_flow_style=False, indent=2, sort_keys=False)


def render_extracted_json(
    extracted_files: list[FileInfo],
    root_path: Path,
    strategy: str,
    criteria,
    include_structure: bool = False,
) -> str:
    """Render extracted file content as JSON.

    Args:
        extracted_files: List of FileInfo objects with loaded content
        root_path: Root path of the repository
        strategy: Selection strategy used
        criteria: Extraction criteria used
        include_structure: Whether structure analysis was included

    Returns:
        JSON formatted string
    """
    import json
    from datetime import datetime

    data = {
        "metadata": {
            "command": f"cedarmapper extract --strategy {strategy} --limit {criteria.limit}",
            "timestamp": datetime.now().isoformat(),
            "root_path": str(root_path),
            "extraction_strategy": strategy,
            "selection_limit": criteria.limit,
            "include_structure": include_structure,
            "total_files_extracted": len(extracted_files),
        },
        "repository_structure": {
            "total_files_extracted": len(extracted_files),
            "selection_strategy": strategy,
            "max_content_length": getattr(criteria, "max_content_length", 10000),
            "include_binary_files": getattr(criteria, "include_binary", False),
            "file_patterns": getattr(criteria, "file_patterns", []),
            "total_tokens": sum(f.token_estimate or 0 for f in extracted_files),
        },
        "content_files": [],
    }

    for file_info in extracted_files:
        entry = {
            "name": file_info.path.name,
            "path": str(file_info.path.relative_to(root_path)),
            "type": "file",
            "size_bytes": file_info.size_bytes,
            "word_count": file_info.word_count,
            "mtime": file_info.mtime.isoformat(),
            "importance_score": file_info.importance_score,
            "token_estimate": file_info.token_estimate,
            "is_binary": file_info.is_binary,
        }

        # Add structure analysis if available
        if include_structure:
            entry.update(
                {
                    "function_count": file_info.function_count,
                    "class_count": file_info.class_count,
                    "import_count": file_info.import_count,
                }
            )

            # Add detailed structure data
            if hasattr(file_info, "functions") and file_info.functions:
                entry["functions"] = file_info.functions
            if hasattr(file_info, "classes") and file_info.classes:
                entry["classes"] = file_info.classes
            if hasattr(file_info, "imports") and file_info.imports:
                entry["imports"] = file_info.imports

        # Add content if available
        if hasattr(file_info, "content") and file_info.content:
            entry["content"] = file_info.content
        elif hasattr(file_info, "content_preview") and file_info.content_preview:
            entry["content_preview"] = file_info.content_preview

        # Add error if present
        if file_info.error:
            entry["error"] = file_info.error

        data["content_files"].append(entry)

    return json.dumps(data, indent=2)


def render_extracted_markdown(
    extracted_files: list[FileInfo],
    root_path: Path,
    strategy: str,
    criteria,
    include_structure: bool = False,
) -> str:
    """Render extracted file content as Markdown.

    Args:
        extracted_files: List of FileInfo objects with loaded content
        root_path: Root path of the repository
        strategy: Selection strategy used
        criteria: Extraction criteria used
        include_structure: Whether structure analysis was included

    Returns:
        Markdown formatted string
    """
    from datetime import datetime

    # Build header
    lines = [
        "# CedarMapper Content Extraction",
        "",
        f"**Strategy:** {strategy}",
        f"**Path:** `{root_path}`",
        f"**Files Extracted:** {len(extracted_files)}",
        f"**Timestamp:** {datetime.now().isoformat()}",
        f"**Include Structure:** {include_structure}",
        "",
    ]

    # Add criteria summary
    if criteria.file_patterns:
        lines.append(f"**File Patterns:** {', '.join(criteria.file_patterns)}")
    lines.append(f"**Limit:** {criteria.limit}")
    lines.append(f"**Include Binary:** {criteria.include_binary}")
    lines.append("")

    # Add file entries
    lines.append("## Extracted Files")
    lines.append("")
    lines.append("| File | Path | Words | Size | Tokens | Binary | Functions | Classes | Imports |")
    lines.append("|-----|------|------|------|--------|----------|--------|--------|")

    for file_info in extracted_files:
        rel_path = str(file_info.path.relative_to(root_path))
        words = file_info.word_count or 0
        size = file_info.size_bytes
        tokens = file_info.token_estimate or 0
        binary = "Yes" if file_info.is_binary else "No"

        functions = str(file_info.function_count) if include_structure else "—"
        classes = str(file_info.class_count) if include_structure else "—"
        imports = str(file_info.import_count) if include_structure else "—"

        lines.append(
            f"| {file_info.path.name} | `{rel_path}` | {words} | {size} | {tokens} | {binary} | {functions} | {classes} | {imports} |"
        )

    # Add content previews for first few files
    if extracted_files and len(extracted_files) <= 3:
        lines.append("")
        lines.append("## Content Previews")
        lines.append("")

        for i, file_info in enumerate(extracted_files[:3]):
            lines.append(f"### {i+1}. {file_info.path.name}")
            lines.append(f"**Path:** `{file_info.path.relative_to(root_path)}`")

            if include_structure:
                lines.append(f"**Functions:** {file_info.function_count}")
                lines.append(f"**Classes:** {file_info.class_count}")
                lines.append(f"**Imports:** {file_info.import_count}")
                lines.append("")

            if hasattr(file_info, "content_preview") and file_info.content_preview:
                preview = file_info.content_preview
                if len(preview) > 500:
                    preview = preview[:500] + "..."
                lines.append("```")
                lines.append(preview)
                lines.append("```")
            else:
                lines.append("*No content preview available*")

            lines.append("")

    return "\n".join(lines)
