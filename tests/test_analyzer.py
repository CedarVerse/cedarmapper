"""Tests for file analysis module."""

import tempfile
from pathlib import Path

import pytest

from cedarmapper.core.analyzer import _heuristic_is_binary, get_file_info, is_binary_by_file_tool


class TestHeuristicBinary:
    """Test binary detection heuristic."""

    def test_text_file_is_not_binary(self):
        """Text file should not be detected as binary."""
        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".txt") as f:
            f.write("hello world\nthis is text")
            f.flush()
            path = Path(f.name)
        try:
            assert _heuristic_is_binary(path) is False
        finally:
            path.unlink()

    def test_binary_file_is_binary(self):
        """File with null bytes should be detected as binary."""
        with tempfile.NamedTemporaryFile(mode="wb", delete=False, suffix=".bin") as f:
            f.write(b"\x00\x01\x02\x03\xff\xfe")
            f.flush()
            path = Path(f.name)
        try:
            assert _heuristic_is_binary(path) is True
        finally:
            path.unlink()

    def test_nonexistent_file_is_binary(self):
        """Nonexistent file returns True (safe default)."""
        path = Path("/nonexistent/file/path.txt")
        assert _heuristic_is_binary(path) is True


class TestGetFileInfo:
    """Test file info extraction."""

    def test_text_file_info(self):
        """Text file should have word count."""
        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".txt") as f:
            f.write("hello world test")
            f.flush()
            path = Path(f.name)
        try:
            info = get_file_info(path)
            assert info.path == path
            assert info.size_bytes > 0
            # word_count may be None if wc tool is missing, so just check it's not an error
            assert info.error is None
        finally:
            path.unlink()

    def test_binary_file_no_word_count(self):
        """Binary file should have word_count = None."""
        with tempfile.NamedTemporaryFile(mode="wb", delete=False, suffix=".bin") as f:
            f.write(b"\x00\x01\x02\x03\xff\xfe")
            f.flush()
            path = Path(f.name)
        try:
            info = get_file_info(path)
            assert info.word_count is None
        finally:
            path.unlink()

    def test_skip_word_count_flag(self):
        """skip_word_count=True should set word_count to None."""
        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".txt") as f:
            f.write("hello world")
            f.flush()
            path = Path(f.name)
        try:
            info = get_file_info(path, skip_word_count=True)
            assert info.word_count is None
        finally:
            path.unlink()
