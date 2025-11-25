"""Tests for CLI module."""
import tempfile
from pathlib import Path

import pytest

from cedarmapper.cli.main import main


class TestCLI:
    """Test command-line interface."""

    def test_cli_basic_run(self):
        """Test basic CLI invocation."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            (tmppath / "test.txt").write_text("hello world")

            # Should exit with 0
            result = main([str(tmppath)])
            assert result == 0

    def test_cli_nonexistent_path(self):
        """Test CLI with nonexistent path."""
        result = main(["/nonexistent/path"])
        assert result == 2

    def test_cli_max_depth_flag(self):
        """Test CLI with --max-depth flag."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            subdir = tmppath / "subdir"
            subdir.mkdir()
            (tmppath / "file1.txt").write_text("hello")
            (subdir / "file2.txt").write_text("world")

            result = main([str(tmppath), "--max-depth", "1"])
            assert result == 0

    def test_cli_skip_word_count_flag(self):
        """Test CLI with --skip-word-count flag."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            (tmppath / "test.txt").write_text("hello world")

            result = main([str(tmppath), "--skip-word-count"])
            assert result == 0

    def test_cli_tree_flag(self):
        """Test CLI with --tree flag."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            (tmppath / "test.txt").write_text("hello world")

            result = main([str(tmppath), "--tree"])
            assert result == 0

    def test_cli_default_path(self):
        """Test CLI with default path (current directory)."""
        result = main([])
        # Should work without error (though may show entire tree)
        assert result == 0
