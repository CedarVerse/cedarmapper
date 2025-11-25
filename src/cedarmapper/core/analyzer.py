"""File analysis: binary detection, word counting, and metadata."""
from __future__ import annotations

import os
import subprocess
from datetime import datetime
from pathlib import Path
from shutil import which
from typing import Optional

from .model import FileInfo


def _tool_exists(name: str) -> bool:
    return which(name) is not None


def is_binary_by_file_tool(path: Path) -> Optional[bool]:
    """Return True if binary, False if text; None if tool missing or error."""
    if not _tool_exists("file"):
        return None
    try:
        # -b to omit filename, --mime-type for type
        res = subprocess.run(
            ["file", "--mime-type", "-b", str(path)],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode != 0:
            return None
        mime = res.stdout.strip()
        # treat text/* and application/xml, application/json, etc as text
        return not mime.startswith("text/")
    except Exception:
        return None


def count_words_with_wc(path: Path) -> Optional[int]:
    """Return word count (int) or None if wc missing or error."""
    if not _tool_exists("wc"):
        return None
    try:
        # Use wc -w filename
        res = subprocess.run(
            ["wc", "-w", str(path)], capture_output=True, text=True, check=False
        )
        if res.returncode != 0:
            return None
        # output like: "<words> <filename>"
        parts = res.stdout.strip().split()
        if not parts:
            return None
        return int(parts[0])
    except Exception:
        return None


def _heuristic_is_binary(path: Path, read_bytes: int = 4096) -> bool:
    """Fallback heuristic: check for null byte in first chunk."""
    try:
        with open(path, "rb") as f:
            chunk = f.read(read_bytes)
            return b"\0" in chunk
    except Exception:
        # if unreadable, treat as binary to avoid decoding attempts
        return True


def get_file_info(path: Path, skip_word_count: bool = False) -> FileInfo:
    """Extract file size, word count, and mtime."""
    try:
        st = path.stat()
        size = st.st_size
        mtime = datetime.fromtimestamp(st.st_mtime)
    except Exception as exc:
        return FileInfo(
            path=path,
            size_bytes=0,
            word_count=None,
            mtime=datetime.fromtimestamp(0),
            error=str(exc),
        )

    # 1) decide binary or not
    is_binary = is_binary_by_file_tool(path)
    if is_binary is None:
        # fallback heuristic: presence of null byte when reading a chunk
        is_binary = _heuristic_is_binary(path)

    if is_binary:
        wc = None
    else:
        if skip_word_count:
            wc = None
        else:
            wc = count_words_with_wc(path)
            # if wc None (tool missing or error), set None and surface later
    return FileInfo(path=path, size_bytes=size, word_count=wc, mtime=mtime)
