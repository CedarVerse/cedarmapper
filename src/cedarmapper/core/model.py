"""Data models for file and directory information."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Union


@dataclass
class FileInfo:
    path: Path
    size_bytes: int
    word_count: Optional[int]  # None for binary or skipped
    mtime: datetime
    error: Optional[str] = None  # store error strings (permissions/tool missing)


@dataclass
class DirInfo:
    path: Path
    size_bytes: int
    word_count: int  # sum of non-binary file word_counts (binary files contribute 0)
    mtime: datetime  # most recent modification time among contained files
    children: List[Union["DirInfo", FileInfo]] = field(default_factory=list)
    error: Optional[str] = None
