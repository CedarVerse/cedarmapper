"""Data models for file and directory information."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path


@dataclass
class FileInfo:
    path: Path
    size_bytes: int
    word_count: int | None  # None for binary or skipped
    mtime: datetime
    error: str | None = None  # store error strings (permissions/tool missing)


@dataclass
class DirInfo:
    path: Path
    size_bytes: int
    word_count: int  # sum of non-binary file word_counts (binary files contribute 0)
    mtime: datetime  # most recent modification time among contained files
    children: list[DirInfo | FileInfo] = field(default_factory=list)
    error: str | None = None
