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
    depth: int = 0  # Node depth in directory tree
    is_binary: bool = False  # Cached binary detection result


@dataclass
class DirInfo:
    path: Path
    size_bytes: int
    word_count: int  # sum of non-binary file word_counts (binary files contribute 0)
    mtime: datetime  # most recent modification time among contained files
    children: list[DirInfo | FileInfo] = field(default_factory=list)
    error: str | None = None
    depth: int = 0  # Node depth in directory tree
    file_count: int = 0  # Number of files in directory
    dir_count: int = 0  # Number of subdirectories in directory
    avg_words_per_file: float = 0  # Average words per file (for text files only)
    avg_size_per_file: float = 0  # Average size per file (bytes)


# YAML-specific structures for structured output
@dataclass
class YAMLHeader:
    command: str
    timestamp: datetime
    root_path: str
    total_files: int
    total_directories: int
    total_bytes: int
    total_words: int
    binary_files: int
    text_files: int


@dataclass
class YAMLRecord:
    name: str
    path: str
    type: str  # "file" or "dir"
    size_bytes: int
    word_count: int | None
    mtime: str
    depth: int
    file_count: int = 0
    dir_count: int = 0
    avg_words_per_file: float = 0
    avg_size_per_file: float = 0
    is_binary: bool = False
    error: str | None = None
