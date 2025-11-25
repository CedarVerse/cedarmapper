"""Tree-like output renderer."""
from __future__ import annotations

from datetime import datetime
from typing import List, Union

from cedarmapper.core.model import DirInfo, FileInfo


def _fmt_count(c: int | None) -> str:
    return "-" if c is None else str(c)


def _fmt_mtime(dt: datetime) -> str:
    return dt.isoformat()


def render_tree(root: DirInfo, max_depth: int = 0) -> str:
    """Render tree structure with word count, bytes, mtime, and path."""
    lines: List[str] = []

    def _render_node(node: Union[DirInfo, FileInfo], depth: int, prefix: str = "") -> None:
        if isinstance(node, FileInfo):
            lines.append(
                f"{_fmt_count(node.word_count):>7} {node.size_bytes:>12} "
                f"{_fmt_mtime(node.mtime):>20} {prefix}{node.path.name}"
            )
        else:
            # DirInfo
            lines.append(
                f"{str(node.word_count):>7} {node.size_bytes:>12} "
                f"{_fmt_mtime(node.mtime):>20} {prefix}{node.path.name}/"
            )
            if depth < max_depth:
                for child in node.children:
                    _render_node(child, depth + 1, prefix=prefix + "    ")

    _render_node(root, 0, "")
    return "\n".join(lines)
