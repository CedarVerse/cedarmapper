"""Directory traversal and aggregation."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Set, Union

from .analyzer import get_file_info
from .model import DirInfo, FileInfo


def walk_directory(
    root: Path, follow_symlinks: bool = False, skip_word_count: bool = False
) -> DirInfo:
    """Traverse directory tree, always fully descend for aggregation."""
    root = root.resolve()
    seen_inodes: Set[tuple[int, int]] = set()  # (st_dev, st_ino)

    def _walk(p: Path) -> DirInfo:
        total_bytes = 0
        total_words = 0
        most_recent = datetime.fromtimestamp(0)
        children = []

        try:
            for entry in sorted(p.iterdir(), key=lambda x: x.name):
                try:
                    if entry.is_dir():
                        if entry.is_symlink() and not follow_symlinks:
                            # treat as empty dir; include dir entry but no descent
                            st = entry.lstat()
                            mtime = datetime.fromtimestamp(st.st_mtime)
                            dirinfo = DirInfo(
                                path=entry,
                                size_bytes=0,
                                word_count=0,
                                mtime=mtime,
                                children=[],
                            )
                        else:
                            # prevent cycles if following symlinks
                            stat = entry.stat() if follow_symlinks else entry.lstat()
                            inode = (stat.st_dev, stat.st_ino)
                            if inode in seen_inodes:
                                continue
                            seen_inodes.add(inode)
                            dirinfo = _walk(entry)
                        total_bytes += dirinfo.size_bytes
                        total_words += dirinfo.word_count
                        if dirinfo.mtime > most_recent:
                            most_recent = dirinfo.mtime
                        children.append(dirinfo)
                    elif entry.is_file() or entry.is_symlink():
                        finfo = get_file_info(entry, skip_word_count=skip_word_count)
                        total_bytes += finfo.size_bytes
                        if finfo.word_count:
                            total_words += finfo.word_count
                        if finfo.mtime > most_recent:
                            most_recent = finfo.mtime
                        children.append(finfo)
                    else:
                        # other (socket, fifo) -> ignore
                        continue
                except PermissionError as e:
                    children.append(
                        FileInfo(
                            path=entry,
                            size_bytes=0,
                            word_count=None,
                            mtime=datetime.fromtimestamp(0),
                            error=str(e),
                        )
                    )
                except Exception as e:
                    children.append(
                        FileInfo(
                            path=entry,
                            size_bytes=0,
                            word_count=None,
                            mtime=datetime.fromtimestamp(0),
                            error=str(e),
                        )
                    )
        except PermissionError as e:
            return DirInfo(
                path=p,
                size_bytes=0,
                word_count=0,
                mtime=datetime.fromtimestamp(0),
                children=[],
                error=str(e),
            )

        # if no files, fallback to directory mtime
        try:
            dstat = p.stat()
            dir_mtime = datetime.fromtimestamp(dstat.st_mtime)
            if dir_mtime > most_recent:
                most_recent = dir_mtime
        except Exception:
            pass

        return DirInfo(
            path=p,
            size_bytes=total_bytes,
            word_count=total_words,
            mtime=most_recent,
            children=children,
        )

    return _walk(root)
