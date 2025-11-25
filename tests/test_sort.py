from cedarmapper.render.sort import parse_sort_spec, SortSpec


def test_parse_simple_keys():
    s = parse_sort_spec("w")
    assert s == [SortSpec(key="w", reverse=False)]

    s = parse_sort_spec("-w")
    assert s == [SortSpec(key="w", reverse=True)]

    s = parse_sort_spec("wi")
    assert s == [SortSpec(key="w", reverse=False), SortSpec(key="i", reverse=False)]


def test_parse_with_dashes_and_spaces():
    s = parse_sort_spec("i-sd")
    assert s == [
        SortSpec(key="i", reverse=False),
        SortSpec(key="s", reverse=True),
        SortSpec(key="d", reverse=False),
    ]

    s = parse_sort_spec("  -n p ")
    assert s == [SortSpec(key="n", reverse=True), SortSpec(key="p", reverse=False)]


def test_parse_empty_or_none():
    assert parse_sort_spec("") == []
    assert parse_sort_spec(" ") == []
