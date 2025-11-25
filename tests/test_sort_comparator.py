from datetime import datetime, timedelta
from cedarmapper.render.sort import parse_sort_spec, make_comparator
from functools import cmp_to_key


class RowLike:
    __slots__ = ("is_dir", "name", "path", "size_bytes", "word_count", "mtime", "depth")

    def __init__(
        self, name, path, size_bytes=0, word_count=None, mtime=None, depth=0, is_dir=False
    ):
        self.is_dir = is_dir
        self.name = name
        self.path = path
        self.size_bytes = size_bytes
        self.word_count = word_count
        self.mtime = mtime or datetime.fromtimestamp(0)
        self.depth = depth


def _rows_to_names(rows):
    return [r.name for r in rows]


def test_comparator_size_and_name():
    # create three rows with different sizes and names
    now = datetime.now()
    a = RowLike("a.txt", "a.txt", size_bytes=10, mtime=now - timedelta(seconds=3), depth=1)
    b = RowLike("b.txt", "b.txt", size_bytes=5, mtime=now - timedelta(seconds=2), depth=1)
    c = RowLike("c.txt", "c.txt", size_bytes=20, mtime=now - timedelta(seconds=1), depth=1)

    rows = [a, b, c]

    # sort by size ascending (s)
    comp = make_comparator(parse_sort_spec("s"))
    sorted_rows = sorted(rows, key=cmp_to_key(comp))
    assert _rows_to_names(sorted_rows) == ["b.txt", "a.txt", "c.txt"]

    # sort by -s (descending)
    comp = make_comparator(parse_sort_spec("-s"))
    sorted_rows = sorted(rows, key=cmp_to_key(comp))
    assert _rows_to_names(sorted_rows) == ["c.txt", "a.txt", "b.txt"]

    # composite: size desc then name asc (s-n with s reversed)
    comp = make_comparator(parse_sort_spec("-sn"))
    sorted_rows = sorted(rows, key=cmp_to_key(comp))
    assert _rows_to_names(sorted_rows) == ["c.txt", "a.txt", "b.txt"]


def test_comparator_depth_and_name():
    now = datetime.now()
    root = RowLike("root", "root/", size_bytes=100, depth=0)
    child1 = RowLike("a.txt", "root/a.txt", size_bytes=10, depth=1)
    child2 = RowLike("b.txt", "root/b.txt", size_bytes=5, depth=2)

    rows = [child2, root, child1]

    # sort primarily by depth (i)
    comp = make_comparator(parse_sort_spec("i"))
    sorted_rows = sorted(rows, key=cmp_to_key(comp))
    assert [r.depth for r in sorted_rows] == [0, 1, 2]
