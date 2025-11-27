"""Tests for CLI module."""

import tempfile
from pathlib import Path

from cedarmapper.cli.main import run_cli


class TestCLI:
    """Test command-line interface."""

    def test_cli_basic_run(self):
        """Test basic CLI invocation returns code 0 and content contains root dir."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            (tmppath / "test.txt").write_text("hello world")

            code, out = run_cli([str(tmppath)])
            assert code == 0
            assert tmppath.name + "/" in out or "test.txt" in out

    def test_cli_nonexistent_path(self):
        """Test CLI with nonexistent path."""
        code, out = run_cli(["/nonexistent/path"])
        assert code == 2
        assert "Path not found" in out

    def test_cli_max_depth_flag(self):
        """Test CLI with --max-depth flag."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            subdir = tmppath / "subdir"
            subdir.mkdir()
            (tmppath / "file1.txt").write_text("hello")
            (subdir / "file2.txt").write_text("world")

            code_flat, out_flat = run_cli([str(tmppath), "--max-depth", "1"])
            code_tree, out_tree = run_cli([str(tmppath), "--max-depth", "1", "--tree"])
            assert code_flat == 0 and code_tree == 0

            # The outputs should be meaningfully different:
            assert out_flat != out_tree
            # tree output should include indentation or directory slash
            assert "/" in out_tree
            # flat output should show paths like "rootname/subdir/..." (no indentation)
            assert tmppath.name + "/" in out_flat

    def test_cli_skip_word_count_flag(self):
        """Test CLI with --skip-word-count flag."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            (tmppath / "test.txt").write_text("hello world")

            code, out = run_cli([str(tmppath), "--skip-word-count", "--skip-header"])
            assert code == 0
            # because we skipped word count, first column should be "-" (or none)
            assert "-" in out.splitlines()[0]

    def test_cli_default_path(self):
        """Test CLI with default path (current directory)."""
        code, out = run_cli([])
        assert code == 0
