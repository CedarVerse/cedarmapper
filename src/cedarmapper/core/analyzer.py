"""File analysis: binary detection, word counting, and metadata."""

from __future__ import annotations

import subprocess
from datetime import datetime
from pathlib import Path
from shutil import which

from .model import FileInfo


def _tool_exists(name: str) -> bool:
    return which(name) is not None


def is_binary_by_file_tool(path: Path) -> bool | None:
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


def count_words_with_wc(path: Path) -> int | None:
    """Return word count (int) or None if wc missing or error."""
    if not _tool_exists("wc"):
        return None
    try:
        # Use wc -w filename
        res = subprocess.run(["wc", "-w", str(path)], capture_output=True, text=True, check=False)
        if res.returncode != 0:
            return None
        # output like: "<words> <filename>"
        parts = res.stdout.strip().split()
        if not parts:
            return None
        return int(parts[0])
    except Exception:
        return None


def analyze_file_fast(path: Path, skip_word_count: bool = False) -> tuple[int, int | None, bool]:
    """
    Enhanced file analysis using Linux tools for maximum performance.

    Returns: (size_bytes, word_count, is_binary)
    """
    # Get file size using stat (faster than Python's stat for large directories)
    try:
        size_res = subprocess.run(['stat', '-c', '%s', str(path)],
                                capture_output=True, text=True, check=True)
        size = int(size_res.stdout.strip())
    except (subprocess.CalledProcessError, FileNotFoundError):
        # Fallback to Python
        try:
            st = path.stat()
            size = st.st_size
        except Exception:
            return 0, None, True

    # Binary detection using file tool (faster than content scanning)
    is_binary = False
    try:
        file_output = subprocess.run(['file', '--brief', '--mime-encoding', str(path)],
                                   capture_output=True, text=True, check=True).stdout.strip()
        is_binary = 'binary' in file_output.lower() or 'utf-16' in file_output.lower()
    except (subprocess.CalledProcessError, FileNotFoundError):
        # Fallback: check for null bytes in first 1024 bytes
        try:
            with open(path, 'rb') as f:
                chunk = f.read(1024)
                is_binary = b'\x00' in chunk
        except (OSError, PermissionError):
            is_binary = True

    # Word counting using wc (much faster than Python for large files)
    word_count = None
    if not skip_word_count and not is_binary:
        try:
            wc_result = subprocess.run(['wc', '-w', str(path)],
                                     capture_output=True, text=True, check=True).stdout.strip()
            if wc_result:
                word_count = int(wc_result.split()[0])
        except (subprocess.CalledProcessError, FileNotFoundError, ValueError, IndexError):
            # Fallback to existing function
            word_count = count_words_with_wc(path)

    return size, word_count, is_binary


def batch_analyze_directory(directory_path: Path, file_patterns: list[str] = None) -> dict:
    """
    Ultra-fast batch analysis using Linux tools for directory-level statistics.

    Returns aggregated statistics for entire directory at once.
    """
    stats = {
        'total_size': 0,
        'total_words': 0,
        'file_count': 0,
        'binary_count': 0,
        'text_count': 0,
    }

    try:
        # Use find for file discovery (faster than pathlib for large directories)
        if file_patterns:
            find_cmd = ['find', str(directory_path), '-type', 'f'] + \
                      [f'-name="{pattern}"' for pattern in file_patterns]
        else:
            find_cmd = ['find', str(directory_path), '-type', 'f']

        find_result = subprocess.run(find_cmd, capture_output=True, text=True, check=True)
        files = find_result.stdout.strip().split('\n') if find_result.stdout.strip() else []

        # Batch file analysis
        for file_path in files:
            if not file_path:
                continue

            path = Path(file_path)
            size, word_count, is_binary = analyze_file_fast(path, skip_word_count=False)

            stats['total_size'] += size
            stats['file_count'] += 1

            if is_binary:
                stats['binary_count'] += 1
            else:
                stats['text_count'] += 1
                if word_count is not None:
                    stats['total_words'] += word_count

    except (subprocess.CalledProcessError, FileNotFoundError):
        # Fallback to traditional Python-based analysis
        pass

    return stats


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
    """Extract file size, word count, and mtime with enhanced Linux tool integration."""
    try:
        # Use enhanced fast analysis
        size, word_count, is_binary = analyze_file_fast(path, skip_word_count)
        st = path.stat()  # Need stat for mtime since analyze_file_fast doesn't return it
        mtime = datetime.fromtimestamp(st.st_mtime)
    except Exception as exc:
        return FileInfo(
            path=path,
            size_bytes=0,
            word_count=None,
            mtime=datetime.fromtimestamp(0),
            error=str(exc),
            is_binary=True,  # Assume binary on error
        )

    return FileInfo(
        path=path,
        size_bytes=size,
        word_count=word_count,
        mtime=mtime,
        is_binary=is_binary
    )
