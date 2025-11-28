"""Directory traversal and aggregation."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from .analyzer import get_file_info
from .model import DirInfo, FileInfo


def walk_directory(
    root: Path,
    follow_symlinks: bool = False,
    skip_word_count: bool = False,
    compute_depth_during_walk: bool = False,
    compute_counts_during_walk: bool = False,
    compute_averages_during_walk: bool = False,
    use_linux_tools: bool = True,
) -> DirInfo:
    """
    Walk directory with conditional computation for performance.

    compute_depth_during_walk: Store depth during traversal if needed for sorting
    compute_counts_during_walk: Count files/dirs if display columns requested
    compute_averages_during_walk: Calculate averages if avg columns requested
    """
    root = root.resolve()
    seen_inodes: set[tuple[int, int]] = set()  # (st_dev, st_ino)

    def _walk(p: Path, depth: int = 0) -> DirInfo:
        total_bytes = 0
        total_words = 0
        most_recent = datetime.fromtimestamp(0)
        children: list[DirInfo | FileInfo] = []
        file_count = 0
        dir_count = 0
        file_sizes = []  # Track sizes for average calculation
        file_word_counts = []  # Track word counts for average calculation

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
                                depth=depth if compute_depth_during_walk else 0,
                            )
                        else:
                            # prevent cycles if following symlinks
                            stat = entry.stat() if follow_symlinks else entry.lstat()
                            inode = (stat.st_dev, stat.st_ino)
                            if inode in seen_inodes:
                                continue
                            seen_inodes.add(inode)
                            dirinfo = _walk(entry, depth + 1)

                        # Set depth for child nodes if computing during walk
                        if compute_depth_during_walk:
                            for child in dirinfo.children:
                                child.depth = depth + 1

                        total_bytes += dirinfo.size_bytes
                        total_words += dirinfo.word_count
                        if dirinfo.mtime > most_recent:
                            most_recent = dirinfo.mtime
                        children.append(dirinfo)
                        dir_count += 1

                    elif entry.is_file() or entry.is_symlink():
                        finfo = get_file_info(entry, skip_word_count=skip_word_count)
                        if compute_depth_during_walk:
                            finfo.depth = depth

                        total_bytes += finfo.size_bytes
                        if finfo.word_count:
                            total_words += finfo.word_count
                        if finfo.mtime > most_recent:
                            most_recent = finfo.mtime
                        children.append(finfo)
                        file_count += 1

                        # Track data for average calculations if needed
                        if compute_averages_during_walk:
                            file_sizes.append(finfo.size_bytes)
                            if finfo.word_count is not None and not finfo.is_binary:
                                file_word_counts.append(finfo.word_count)
                    else:
                        # other (socket, fifo) -> ignore
                        continue
                except PermissionError as e:
                    error_info = FileInfo(
                        path=entry,
                        size_bytes=0,
                        word_count=None,
                        mtime=datetime.fromtimestamp(0),
                        error=str(e),
                        depth=depth if compute_depth_during_walk else 0,
                    )
                    children.append(error_info)
                    file_count += 1
                except Exception as e:
                    error_info = FileInfo(
                        path=entry,
                        size_bytes=0,
                        word_count=None,
                        mtime=datetime.fromtimestamp(0),
                        error=str(e),
                        depth=depth if compute_depth_during_walk else 0,
                    )
                    children.append(error_info)
                    file_count += 1
        except PermissionError as e:
            return DirInfo(
                path=p,
                size_bytes=0,
                word_count=0,
                mtime=datetime.fromtimestamp(0),
                children=[],
                error=str(e),
                depth=depth if compute_depth_during_walk else 0,
                file_count=0,
                dir_count=0,
                avg_words_per_file=0,
                avg_size_per_file=0,
            )

        # if no files, fallback to directory mtime
        try:
            dstat = p.stat()
            dir_mtime = datetime.fromtimestamp(dstat.st_mtime)
            if dir_mtime > most_recent:
                most_recent = dir_mtime
        except Exception:
            pass

        # Calculate averages if requested
        avg_words_per_file = 0
        avg_size_per_file = 0
        if compute_averages_during_walk and file_count > 0:
            # Average size per file
            avg_size_per_file = total_bytes / file_count

            # Average words per text file (excluding binary files)
            if file_word_counts:
                avg_words_per_file = sum(file_word_counts) / len(file_word_counts)

        return DirInfo(
            path=p,
            size_bytes=total_bytes,
            word_count=total_words,
            mtime=most_recent,
            children=children,
            depth=depth if compute_depth_during_walk else 0,
            file_count=file_count if compute_counts_during_walk else 0,
            dir_count=dir_count if compute_counts_during_walk else 0,
            avg_words_per_file=avg_words_per_file if compute_averages_during_walk else 0,
            avg_size_per_file=avg_size_per_file if compute_averages_during_walk else 0,
        )

    return _walk(root)
