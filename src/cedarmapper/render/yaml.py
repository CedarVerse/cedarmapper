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
            if getattr(child, 'is_binary', False):
                count += 1
        elif isinstance(child, DirInfo):
            count += _calculate_binary_files(child)
    return count


def _calculate_text_files(node: DirInfo) -> int:
    """Recursively count all text files in the directory tree."""
    count = 0
    for child in node.children:
        if isinstance(child, FileInfo):
            if not getattr(child, 'is_binary', True):  # Default to binary if unknown
                count += 1
        elif isinstance(child, DirInfo):
            count += _calculate_text_files(child)
    return count


def _convert_to_yaml_records(
    node: DirInfo | FileInfo,
    records: list[YAMLRecord],
    max_depth: int,
    depth: int = 0,
    root_path: Path | None = None
) -> None:
    """Recursively convert DirInfo/FileInfo tree to YAML records."""
    if max_depth > 0 and depth >= max_depth:
        return

    if root_path is None:
        root_path = node.path if isinstance(node, DirInfo) else node.path.parent

    if isinstance(node, DirInfo):
        # Use enhanced fields if available, otherwise compute
        file_count = getattr(node, 'file_count', 0)
        dir_count = getattr(node, 'dir_count', 0)
        avg_words_per_file = getattr(node, 'avg_words_per_file', 0)
        avg_size_per_file = getattr(node, 'avg_size_per_file', 0)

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
        is_binary = getattr(node, 'is_binary', False)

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
        'metadata': {
            'command': header.command,
            'timestamp': header.timestamp.isoformat(),
            'root_path': header.root_path,
        },
        'summary': {
            'total_files': header.total_files,
            'total_directories': header.total_directories,
            'total_bytes': header.total_bytes,
            'total_words': header.total_words,
            'binary_files': header.binary_files,
            'text_files': header.text_files,
        }
    }

    # Build entries
    entries_data = {
        'entries': []
    }

    for record in records:
        entry = {
            'name': record.name,
            'path': record.path,
            'type': record.type,
            'size_bytes': record.size_bytes,
            'mtime': record.mtime,
            'depth': record.depth,
        }

        # Add word count only if available
        if record.word_count is not None:
            entry['word_count'] = record.word_count

        # Add directory-specific fields
        if record.type == "dir":
            entry.update({
                'file_count': record.file_count,
                'dir_count': record.dir_count,
                'avg_words_per_file': record.avg_words_per_file,
                'avg_size_per_file': record.avg_size_per_file,
            })

        # Add file-specific fields
        if record.type == "file":
            entry['is_binary'] = record.is_binary

        # Add error if present
        if record.error:
            entry['error'] = record.error

        entries_data['entries'].append(entry)

    # Format with proper YAML settings
    front_matter_yaml = yaml.dump(
        front_matter_data,
        default_flow_style=False,
        indent=2,
        sort_keys=False
    )

    entries_yaml = yaml.dump(
        entries_data,
        default_flow_style=False,
        indent=2,
        sort_keys=False
    )

    return f"---\n{front_matter_yaml}---\n{entries_yaml}"