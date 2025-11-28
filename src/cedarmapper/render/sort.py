"""Parsing and comparator factory for flexible --sort strings.

Sort spec grammar (informal):
  - A series of single-letter keys, optionally prefixed by '-' for reverse.
  - Keys:
      w = word count
      d = date (mtime)
      s = size (bytes)
      i = indent / depth
      n = name (basename)
      p = path (display path)
      f = file count (directories only)
      r = directory count (directories only)  # 'r' to avoid conflict with 'd' for date
      a = average words per file (directories only)
      z = average size per file (directories only)  # 'z' to avoid conflicts
      b = binary flag (files only)
  - Examples:
      "w"     -> word count ascending
      "-w"    -> word count descending
      "wi"    -> word count, then indent
      "i-sd"  -> indent (asc), then size (desc), then date (asc)
      "faz"   -> file count, then avg words, then avg size
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import datetime


# one spec item
@dataclass(frozen=True)
class SortSpec:
    key: str
    reverse: bool = False


def parse_sort_spec(spec: str) -> list[SortSpec]:
    """Parse a spec string like 'wi-sd' into [SortSpec(...), ...]."""
    specs: list[SortSpec] = []
    if not spec:
        return specs
    negate = False
    for ch in spec:
        if ch == "-":
            negate = True
            continue
        if ch.isspace():
            continue
        specs.append(SortSpec(key=ch, reverse=negate))
        negate = False
    return specs


def _safe_num(v: int | None) -> float:
    """Normalize numeric values; treat None as -inf so that present numbers sort after absent ones."""
    if v is None:
        return float("-inf")
    return float(v)


def make_comparator(specs: Iterable[SortSpec]) -> Callable[[object, object], int]:
    """
    Return a comparator function suitable for cmp_to_key, that compares two
    *display records*.

    A display record is an object with attributes used below:
      - .is_dir: bool
      - .name: basename string
      - .path: full display path string (parent_path + name)
      - .size_bytes: int
      - .word_count: int | None
      - .mtime: datetime
      - .depth: int
      - .file_count: int (directories only)
      - .dir_count: int (directories only)
      - .avg_words_per_file: float (directories only)
      - .avg_size_per_file: float (directories only)
      - .is_binary: bool (files only)
    """
    specs = list(specs)

    def _cmp(a, b) -> int:
        for s in specs:
            key = s.key
            rev = -1 if s.reverse else 1

            va: float | str
            vb: float | str

            if key == "w":
                va = _safe_num(a.word_count)
                vb = _safe_num(b.word_count)
            elif key == "s":
                va = float(a.size_bytes)
                vb = float(b.size_bytes)
            elif key == "d":
                # compare timestamps (seconds resolution ok)
                ta = a.mtime.timestamp() if isinstance(a.mtime, datetime) else 0.0
                tb = b.mtime.timestamp() if isinstance(b.mtime, datetime) else 0.0
                va, vb = float(ta), float(tb)
            elif key == "i":
                va, vb = float(a.depth), float(b.depth)
            elif key == "n":
                va, vb = (a.name or "").lower(), (b.name or "").lower()
            elif key == "p":
                va, vb = (a.path or "").lower(), (b.path or "").lower()
            elif key == "f":
                # File count (directories only)
                va = float(getattr(a, 'file_count', 0))
                vb = float(getattr(b, 'file_count', 0))
            elif key == "r":
                # Directory count (directories only)
                va = float(getattr(a, 'dir_count', 0))
                vb = float(getattr(b, 'dir_count', 0))
            elif key == "a":
                # Average words per file (directories only)
                va = float(getattr(a, 'avg_words_per_file', 0))
                vb = float(getattr(b, 'avg_words_per_file', 0))
            elif key == "z":
                # Average size per file (directories only)
                va = float(getattr(a, 'avg_size_per_file', 0))
                vb = float(getattr(b, 'avg_size_per_file', 0))
            elif key == "b":
                # Binary flag (files only)
                # False (text) < True (binary), so text files come first
                va = 0.0 if not getattr(a, 'is_binary', True) else 1.0
                vb = 0.0 if not getattr(b, 'is_binary', True) else 1.0
            else:
                # unknown key -> fallback to name
                va, vb = (a.name or "").lower(), (b.name or "").lower()

            # numeric comparison
            if isinstance(va, (int, float)) and isinstance(vb, (int, float)):
                if va < vb:
                    return -1 * rev
                if va > vb:
                    return 1 * rev
            else:
                # string comparison
                if va < vb:  # type: ignore[operator]
                    return -1 * rev
                if va > vb:  # type: ignore[operator]
                    return 1 * rev
            # else equal -> continue to next spec
        return 0

    return _cmp
