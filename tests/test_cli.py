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

            # Test with header - Words column should be missing
            code, out = run_cli([str(tmppath), "--skip-word-count"])
            assert code == 0
            lines = out.splitlines()
            header = lines[0]
            # Words column should not be in header
            assert "Words" not in header
            # Size column should be present
            assert "Size" in header
            # First data line should start with size, not "-"
            data_line = lines[1]
            assert not data_line.startswith("-")
            assert data_line[0].isdigit() or data_line[0].isspace()

            # Test with --skip-header - should start directly with size
            code, out_no_header = run_cli([str(tmppath), "--skip-word-count", "--skip-header"])
            assert code == 0
            # Should not contain "- " (space after dash) which would indicate Words column
            first_line = out_no_header.splitlines()[0]
            assert "- " not in first_line  # No "- " pattern (Words column would show this)
            # Should start with digits (size) or spaces (alignment)
            assert first_line[0].isdigit() or first_line[0].isspace()

    def test_cli_default_path(self):
        """Test CLI with default path (current directory)."""
        code, out = run_cli([])
        assert code == 0

    def test_skip_word_count_column_combinations(self):
        """Test --skip-word-count with different flag combinations."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            (tmppath / "test.txt").write_text("hello world test")
            (tmppath / "subdir").mkdir()
            (tmppath / "subdir" / "file2.txt").write_text("more content")

            # Test 1: --skip-word-count + --skip-date (Size + Path only)
            code, out = run_cli([str(tmppath), "--skip-word-count", "--skip-date"])
            assert code == 0
            lines = out.splitlines()
            header = lines[0]
            # Should contain Size and Path but not Words or Modified
            assert "Words" not in header
            assert "Modified" not in header
            assert "Size" in header
            assert "Path" in header

            # Test 2: --skip-word-count + --date-format day (Size + Modified + Path)
            code, out = run_cli([str(tmppath), "--skip-word-count", "--date-format", "day"])
            assert code == 0
            lines = out.splitlines()
            header = lines[0]
            # Should contain Size, Modified, and Path but not Words
            assert "Words" not in header
            assert "Size" in header
            assert "Modified" in header
            assert "Path" in header

            # Test 3: --skip-word-count + --tree mode
            code, out = run_cli([str(tmppath), "--skip-word-count", "--tree"])
            assert code == 0
            lines = out.splitlines()
            header = lines[0]
            assert "Words" not in header
            assert "Size" in header

            # Test 4: --skip-word-count + --skip-header + --skip-totals
            code, out = run_cli(
                [str(tmppath), "--skip-word-count", "--skip-header", "--skip-totals"]
            )
            assert code == 0
            lines = out.splitlines()
            # Should have only data lines, no headers or totals
            for line in lines:
                assert not line.startswith("Words")
                assert not line.startswith("TOTAL")
                assert "- " not in line  # No "- " pattern since Words column is hidden

            # Test 5: Normal mode (without --skip-word-count) should show Words column
            code, out_normal = run_cli([str(tmppath)])
            assert code == 0
            lines_normal = out_normal.splitlines()
            header_normal = lines_normal[0]
            assert "Words" in header_normal
            assert "Size" in header_normal

    def test_skip_word_count_tree_mode_structure(self):
        """Test that tree structure is preserved with --skip-word-count."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            (tmppath / "root.txt").write_text("root content")
            subdir = tmppath / "subdir"
            subdir.mkdir()
            (subdir / "child.txt").write_text("child content")
            subsub = subdir / "subsub"
            subsub.mkdir()
            (subsub / "deep.txt").write_text("deep content")

            # Test tree mode with --skip-word-count
            code, out_tree = run_cli(
                [str(tmppath), "--tree", "--skip-word-count", "--max-depth", "2"]
            )
            assert code == 0
            lines = out_tree.splitlines()

            # Should have header and tree structure
            header = lines[0]
            assert "Words" not in header
            assert "Size" in header

            # Should have tree characters in data lines
            data_lines = lines[1:]
            has_tree_chars = any(
                "├── " in line or "└── " in line or "│  " in line for line in data_lines
            )
            assert has_tree_chars

            # No "- " pattern in data lines since Words column is hidden
            for line in data_lines:
                # Skip separator and totals lines (contain only dashes and spaces)
                if set(line) <= {"-", " "}:
                    continue
                if line.strip() == "TOTAL":
                    continue
                # Data lines should not have "- " pattern from Words column
                assert "- " not in line
