"""Shared utilities for renderers: formatting, headers, and totals."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import NamedTuple

from cedarmapper.core.model import DirInfo, FileInfo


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
    ):
        self.tree_only = tree_only
        self.show_word_count = show_word_count
        self.skip_word_count = skip_word_count
        self.skip_date = skip_date
        self.date_format = date_format
        self.explicit_date_format = explicit_date_format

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

    def get_active_columns(self) -> list[ColumnSpec]:
        """Return columns that should be displayed based on config."""
        specs = []

        # Note: Date position logic is handled in format_data_row
        # to support tree_only with date re-added via date_format
        if self.should_show_words():
            specs.append(ColumnSpec("Words", 7, _fmt_count))
        if self.should_show_size():
            specs.append(ColumnSpec("Size", 12, lambda x: str(x)))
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

    # Words column
    if config.should_show_words():
        word_count = getattr(node, "word_count", None)
        columns.append(f"{_fmt_count(word_count):>7}")

    # Size column
    if config.should_show_size():
        columns.append(f"{node.size_bytes:>12}")

    # Date column
    if config.should_show_date():
        date_str = _fmt_mtime(node.mtime, config.date_format)
        columns.append(f"{date_str:>19}")

    # Combine columns and path
    if prefix:
        return " ".join(columns) + f" {prefix}{path}" if columns else f"{prefix}{path}"
    else:
        return " ".join(columns) + f" {path}" if columns else path


def _fmt_mtime(dt: datetime, format_mode: str) -> str:
    """Format modification time for display."""
    if format_mode == "day":
        return dt.date().isoformat()
    # default: seconds
    return dt.replace(microsecond=0).isoformat()
