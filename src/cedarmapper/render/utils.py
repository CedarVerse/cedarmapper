"""Shared utilities for renderers: formatting, headers, and totals."""

from __future__ import annotations

from datetime import datetime
from typing import NamedTuple

from cedarmapper.core.model import DirInfo


class ColumnSpec(NamedTuple):
    """Column specification for headers/totals."""
    name: str
    width: int
    formatter: callable


def get_column_specs(date_mode: str) -> list[ColumnSpec]:
    """Get column specifications based on date mode."""
    specs = [
        ColumnSpec("Words", 7, _fmt_count),
        ColumnSpec("Size", 12, lambda x: str(x)),
    ]
    if date_mode != "none":
        specs.append(ColumnSpec("Modified", 19, lambda dt: _fmt_mtime(dt, date_mode)))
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
            value = root.mtime
            formatted_value = spec.formatter(value)
        else:
            formatted_value = ""
        parts.append(f"{formatted_value:>{spec.width}}")

    if show_path:
        parts.append("TOTAL")
    return " ".join(parts)


def _fmt_count(c: int | None) -> str:
    """Format word count for display."""
    return "-" if c is None else str(c)


def _fmt_mtime(dt: datetime, mode: str) -> str:
    """Format modification time for display."""
    if mode == "none":
        return ""
    if mode == "day":
        return dt.date().isoformat()
    return dt.replace(microsecond=0).isoformat()