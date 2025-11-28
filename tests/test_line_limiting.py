"""Comprehensive tests for line limiting functionality."""

from __future__ import annotations

import tempfile
from pathlib import Path

from cedarmapper.cli.main import run_cli


class TestLineLimiting:
    """Test line limiting functionality in both flat and tree modes."""

    def test_line_limit_basic_functionality(self):
        """Test that line limiting reduces output size."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            # Create 10 files
            for i in range(10):
                (tmppath / f"file{i}.txt").write_text(f"content {i}")

            # Test without line limit first - should show all items
            code_unlimited, out_unlimited = run_cli([str(tmppath), "--max-depth", "1"])
            assert code_unlimited == 0

            # Test with line limit - should show fewer items
            code_limited, out_limited = run_cli(
                [str(tmppath), "--max-depth", "1", "--line-limit", "3"]
            )
            assert code_limited == 0

            # The limited output should be shorter than unlimited output
            unlimited_lines = len(out_unlimited.strip().splitlines())
            limited_lines = len(out_limited.strip().splitlines())
            assert limited_lines < unlimited_lines

            # Both should have the basic structure
            assert "Words" in out_limited
            assert "Size" in out_limited
            assert "Modified" in out_limited

    def test_negative_n_format_works(self):
        """Test that -N format for line limiting works."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            # Create 5 files
            for i in range(5):
                (tmppath / f"test{i}.txt").write_text(f"test {i}")

            code, out = run_cli([str(tmppath), "-2"])
            assert code == 0
            # Basic sanity check that command works and output is reasonable
            assert "Words" in out or "test" in out

    def test_original_failing_case_now_works(self):
        """Test the exact case that was failing: -t -d 1 -3."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            # Create nested structure similar to what was failing
            for i in range(5):
                (tmppath / f"file{i}.txt").write_text(f"content {i}")

            subdir = tmppath / "subdir"
            subdir.mkdir()
            for i in range(3):
                (subdir / f"subfile{i}.txt").write_text(f"subcontent {i}")

            # Test the exact command that was failing before Click integration
            code, out = run_cli([str(tmppath), "-t", "-d", "1", "-3"])
            assert code == 0
            # Should have some tree structure output
            assert "├── " in out or "└── " in out or "/" in out

    def test_line_limit_with_sorting(self):
        """Test line limiting combined with sorting."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            # Create files with different sizes for sorting
            (tmppath / "small.txt").write_text("small")
            (tmppath / "large.txt").write_text("x" * 1000)
            (tmppath / "medium.txt").write_text("x" * 100)

            # Test combination of line limiting and sorting
            code, out = run_cli(
                [
                    str(tmppath),
                    "--max-depth",
                    "1",
                    "--sort",
                    "-s",  # Sort by size descending
                    "--line-limit",
                    "2",
                ]
            )
            assert code == 0
            # Should have basic structure
            assert "Words" in out or "Size" in out

    def test_line_limit_error_handling(self):
        """Test error handling for invalid line limit values."""
        # Test zero value
        code, out = run_cli(["--line-limit", "0"])
        assert code == 2
        assert "positive integer" in out.lower()

        # Test negative value
        code, out = run_cli(["--line-limit", "-5"])
        assert code == 2
        assert "positive integer" in out.lower()

    def test_both_formats_work_equivalently(self):
        """Test that --line-limit N and -N produce equivalent results."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            # Create some files
            for i in range(3):
                (tmppath / f"test{i}.txt").write_text(f"content {i}")

            # Test both formats
            code1, out1 = run_cli([str(tmppath), "--max-depth", "1", "--line-limit", "2"])
            code2, out2 = run_cli([str(tmppath), "--max-depth", "1", "-2"])

            assert code1 == 0 and code2 == 0
            # Both should produce the same line count
            lines1 = len(out1.strip().splitlines())
            lines2 = len(out2.strip().splitlines())
            assert lines1 == lines2
