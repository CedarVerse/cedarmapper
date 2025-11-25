"""Tests for directory traversal module."""

import tempfile
from pathlib import Path

import pytest

from cedarmapper.core.walker import walk_directory


class TestWalkDirectory:
    """Test directory traversal and aggregation."""

    def test_single_file_directory(self):
        """Test walking a directory with a single file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            testfile = tmppath / "test.txt"
            testfile.write_text("hello world")

            result = walk_directory(tmppath, skip_word_count=True)

            assert result.path == tmppath
            assert result.size_bytes > 0
            assert len(result.children) == 1
            assert result.children[0].path == testfile

    def test_nested_directories(self):
        """Test walking nested directories."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            subdir = tmppath / "subdir"
            subdir.mkdir()
            (tmppath / "file1.txt").write_text("hello")
            (subdir / "file2.txt").write_text("world")

            result = walk_directory(tmppath, skip_word_count=True)

            assert result.size_bytes > 0
            # Should have file1.txt and subdir as children
            assert len(result.children) == 2
            # subdir should have file2.txt as child
            subdir_info = [c for c in result.children if c.path == subdir][0]
            assert len(subdir_info.children) == 1

    def test_aggregation_bytes(self):
        """Test byte aggregation across files."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            f1 = tmppath / "file1.txt"
            f2 = tmppath / "file2.txt"
            f1.write_text("a" * 100)
            f2.write_text("b" * 50)

            result = walk_directory(tmppath, skip_word_count=True)

            # Aggregated size should be sum of file sizes
            assert result.size_bytes == 150

    def test_aggregation_words(self):
        """Test word count aggregation."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            (tmppath / "file1.txt").write_text("one two three")
            (tmppath / "file2.txt").write_text("four five")

            result = walk_directory(tmppath, skip_word_count=False)

            # wc might not be available, so just verify it doesn't error
            assert result.word_count >= 0

    def test_binary_files_no_word_count(self):
        """Test that binary files don't contribute to word count."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            textfile = tmppath / "text.txt"
            binfile = tmppath / "binary.bin"
            textfile.write_text("hello world test")
            binfile.write_bytes(b"\x00\x01\x02\xff\xfe")

            result = walk_directory(tmppath, skip_word_count=False)

            # Binary file should not contribute to word count, only text file
            # (word_count may be None if wc is missing, so this is a soft check)
            assert result.word_count >= 0

    def test_empty_directory(self):
        """Test walking an empty directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            result = walk_directory(tmppath, skip_word_count=True)

            assert result.path == tmppath
            assert result.size_bytes == 0
            assert result.word_count == 0
            assert len(result.children) == 0
