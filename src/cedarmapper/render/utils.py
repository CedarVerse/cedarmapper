"""Shared utilities for renderers: formatting, headers, and totals."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import NamedTuple

from cedarmapper.core.model import DirInfo, FileInfo


# Helper class for display row formatting
class _DisplayRow:
    """Helper class for formatting display rows with all necessary data."""

    def __init__(
        self,
        node: DirInfo | FileInfo,
        prefix: str = "",
        path: str = "",
        depth: int = 0,
        file_count: int = 0,
        dir_count: int = 0,
        avg_words_per_file: float = 0,
        avg_size_per_file: float = 0,
    ):
        self.node = node
        self.prefix = prefix
        self.path = path
        self.depth = depth
        self.file_count = file_count
        self.dir_count = dir_count
        self.avg_words_per_file = avg_words_per_file
        self.avg_size_per_file = avg_size_per_file


class ColumnSpec(NamedTuple):
    """Column specification for headers/totals."""

    name: str
    width: int
    formatter: Callable


class DisplayConfig:
    """Centralized configuration for display options."""

    def __init__(
        self,
        tree_only: bool = False,
        show_word_count: bool = False,
        skip_word_count: bool = False,
        skip_date: bool = False,
        date_format: str = "seconds",
        explicit_date_format: bool = False,
        show_node_depth: bool = False,
        skip_node_depth: bool = False,
        show_file_count: bool = False,
        show_dir_count: bool = False,
        show_avg_words: bool = False,
        show_avg_size: bool = False,
        yaml_output: bool = False,
        separate_prefix_column: bool = False,
    ):
        self.tree_only = tree_only
        self.show_word_count = show_word_count
        self.skip_word_count = skip_word_count
        self.skip_date = skip_date
        self.date_format = date_format
        self.explicit_date_format = explicit_date_format
        self.show_node_depth = show_node_depth
        self.skip_node_depth = skip_node_depth
        self.show_file_count = show_file_count
        self.show_dir_count = show_dir_count
        self.show_avg_words = show_avg_words
        self.show_avg_size = show_avg_size
        self.yaml_output = yaml_output
        self.separate_prefix_column = separate_prefix_column

    def should_show_words(self) -> bool:
        """Determine if words column should be shown."""
        if self.tree_only:
            return False
        return (not self.skip_word_count) or self.show_word_count

    def should_show_date(self) -> bool:
        """Determine if date column should be shown."""
        if self.tree_only:
            # Show date only if user explicitly set date_format with tree_only
            return self.explicit_date_format and not self.skip_date
        return not self.skip_date

    def should_show_size(self) -> bool:
        """Determine if size column should be shown."""
        # In tree_only mode, never show size column (even with date)
        return not self.tree_only

    def should_show_node_depth(self) -> bool:
        return self.show_node_depth and not self.skip_node_depth

    def should_show_file_count(self) -> bool:
        if self.tree_only or self.yaml_output:
            return False
        return self.show_file_count

    def should_show_dir_count(self) -> bool:
        if self.tree_only or self.yaml_output:
            return False
        return self.show_dir_count

    def should_show_avg_words(self) -> bool:
        if self.tree_only or self.yaml_output:
            return False
        return self.show_avg_words

    def should_show_avg_size(self) -> bool:
        if self.tree_only or self.yaml_output:
            return False
        return self.show_avg_size

    def get_active_columns(self) -> list[ColumnSpec]:
        """Return columns that should be displayed based on config."""
        specs = []

        # Note: Date position logic is handled in format_data_row
        # to support tree_only with date re-added via date_format
        if self.should_show_words():
            specs.append(ColumnSpec("Words", 7, _fmt_count))
        if self.should_show_size():
            specs.append(ColumnSpec("Size", 12, lambda x: str(x)))

        # New columns
        if self.should_show_node_depth():
            specs.append(ColumnSpec("Depth", 5, lambda d: str(getattr(d, "depth", 0)).rjust(5)))

        if self.should_show_file_count():
            specs.append(
                ColumnSpec("Files", 6, lambda d: str(getattr(d, "file_count", 0)).rjust(6))
            )

        if self.should_show_dir_count():
            specs.append(ColumnSpec("Dirs", 5, lambda d: str(getattr(d, "dir_count", 0)).rjust(5)))

        if self.should_show_avg_words():
            # Show "—" for files, avg for directories
            def format_avg_words(d):
                if isinstance(d.node, FileInfo):
                    return "—".rjust(8)
                avg = getattr(d, "avg_words_per_file", 0)
                return f"{avg:.1f}".rjust(8) if avg > 0 else "—".rjust(8)

            specs.append(ColumnSpec("Avg-W", 8, format_avg_words))

        if self.should_show_avg_size():
            # Show "—" for files, avg for directories
            def format_avg_size(d):
                if isinstance(d.node, FileInfo):
                    return "—".rjust(9)
                avg = getattr(d, "avg_size_per_file", 0)
                return f"{avg:,.0f}".rjust(9) if avg > 0 else "—".rjust(9)

            specs.append(ColumnSpec("Avg-S", 9, format_avg_size))

        if self.separate_prefix_column:
            specs.append(ColumnSpec("", 4, lambda d: getattr(d, "prefix", "")))

        if self.should_show_date():
            specs.append(ColumnSpec("Modified", 19, lambda dt: _fmt_mtime(dt, self.date_format)))

        return specs


def get_column_specs(
    date_format: str, skip_word_count: bool = False, skip_date: bool = False
) -> list[ColumnSpec]:
    """Get column specifications based on date format and skip preferences."""
    specs = []
    if not skip_word_count:
        specs.append(ColumnSpec("Words", 7, _fmt_count))
    specs.append(ColumnSpec("Size", 12, lambda x: str(x)))
    if not skip_date:
        specs.append(ColumnSpec("Modified", 19, lambda dt: _fmt_mtime(dt, date_format)))
    return specs


def format_header_row(column_specs: list[ColumnSpec], show_path: bool = True) -> str:
    """Format header row with column names."""
    parts = [f"{spec.name:>{spec.width}}" for spec in column_specs]
    if show_path:
        parts.append("Path")
    return " ".join(parts)


def format_separator_row(column_specs: list[ColumnSpec], show_path: bool = True) -> str:
    """Format separator row with dashes matching column widths."""
    parts = ["-" * spec.width for spec in column_specs]
    if show_path:
        parts.append("-" * 20)  # Reasonable width for Path column
    return " ".join(parts)


def format_totals_row(column_specs: list[ColumnSpec], root: DirInfo, show_path: bool = True) -> str:
    """Format totals row using same column alignment."""
    parts = []
    for spec in column_specs:
        if spec.name == "Words":
            value = root.word_count
            formatted_value = spec.formatter(value)
        elif spec.name == "Size":
            value = root.size_bytes
            formatted_value = spec.formatter(value)
        elif spec.name == "Modified":
            # For Modified column, we need to use a date formatter that handles datetime
            # This is a bit tricky since the ColumnSpec formatter can vary
            formatted_value = _fmt_mtime(root.mtime, "seconds")  # Default format
        else:
            formatted_value = ""
        parts.append(f"{formatted_value:>{spec.width}}")

    if show_path:
        parts.append("TOTAL")
    return " ".join(parts)


def _fmt_count(c: int | None) -> str:
    """Format word count for display."""
    return "-" if c is None else str(c)


def format_data_row(
    config: DisplayConfig, node: FileInfo | DirInfo, path: str, prefix: str = ""
) -> str:
    """Format a single data row based on display configuration."""
    columns = []

    # New columns first (as per get_active_columns order)
    if config.should_show_node_depth():
        depth = getattr(node, "depth", 0)
        columns.append(f"{depth:>5}")

    if config.should_show_file_count():
        file_count = getattr(node, "file_count", 0) if isinstance(node, DirInfo) else 0
        columns.append(f"{file_count:>6}")

    if config.should_show_dir_count():
        dir_count = getattr(node, "dir_count", 0) if isinstance(node, DirInfo) else 0
        columns.append(f"{dir_count:>5}")

    if config.should_show_avg_words():
        # Show "—" for files, avg for directories
        if isinstance(node, FileInfo):
            columns.append("      ".rjust(8))  # "—" for files
        else:
            avg = getattr(node, "avg_words_per_file", 0)
            columns.append(f"{avg:.1f}".rjust(8) if avg > 0 else "      ".rjust(8))

    if config.should_show_avg_size():
        # Show "—" for files, avg for directories
        if isinstance(node, FileInfo):
            columns.append("         ".rjust(9))  # "—" for files
        else:
            avg = getattr(node, "avg_size_per_file", 0)
            columns.append(f"{avg:,.0f}".rjust(9) if avg > 0 else "         ".rjust(9))

    if config.separate_prefix_column:
        columns.append(f"{prefix:>4}")

    # Original columns (Words, Size, Date)
    if config.should_show_words():
        word_count = getattr(node, "word_count", None)
        columns.append(f"{_fmt_count(word_count):>7}")

    if config.should_show_size():
        columns.append(f"{node.size_bytes:>12}")

    if config.should_show_date():
        date_str = _fmt_mtime(node.mtime, config.date_format)
        columns.append(f"{date_str:>19}")

    # Combine columns and path
    if config.separate_prefix_column:
        # Prefix already handled as separate column
        return " ".join(columns) + f" {path}" if columns else path
    elif prefix:
        return " ".join(columns) + f" {prefix}{path}" if columns else f"{prefix}{path}"
    else:
        return " ".join(columns) + f" {path}" if columns else path


def _fmt_mtime(dt: datetime, format_mode: str) -> str:
    """Format modification time for display."""
    if format_mode == "day":
        return dt.date().isoformat()
    # default: seconds
    return dt.replace(microsecond=0).isoformat()
