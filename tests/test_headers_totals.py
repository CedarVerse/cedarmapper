"""Tests for headers and totals functionality."""

import tempfile
from pathlib import Path

from cedarmapper.cli.main import run_cli


class TestHeadersTotals:
    """Test headers and totals display logic."""

    def test_headers_enabled_by_default_multiple_items_flat(self):
        """Verify headers shown by default when multiple items in flat mode."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            (tmppath / "file1.txt").write_text("hello world")
            (tmppath / "file2.txt").write_text("foo bar")

            code, out = run_cli([str(tmppath), "--max-depth", "1"])
            assert code == 0
            lines = out.strip().splitlines()

            # Should have header + 3 data lines + separator + totals
            assert len(lines) >= 5
            # Header should contain column names
            assert "Words" in lines[0]
            assert "Size" in lines[0]
            assert "Modified" in lines[0]
            assert "Path" in lines[0]

    def test_headers_enabled_by_default_multiple_items_tree(self):
        """Verify headers shown by default when multiple items in tree mode."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            (tmppath / "file1.txt").write_text("hello world")
            (tmppath / "file2.txt").write_text("foo bar")

            code, out = run_cli([str(tmppath), "--tree", "--max-depth", "1"])
            assert code == 0
            lines = out.strip().splitlines()

            # Should have header + data lines + separator + totals
            assert len(lines) >= 5
            # Header should contain column names
            assert "Words" in lines[0]
            assert "Size" in lines[0]
            assert "Modified" in lines[0]
            assert "Path" in lines[0]

    def test_totals_only_when_multiple_items_flat(self):
        """Verify totals only shown when ≥2 data rows in flat mode."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            (tmppath / "single.txt").write_text("hello world")

            code, out = run_cli([str(tmppath)])
            assert code == 0
            lines = out.strip().splitlines()

            # Should have header + 1 data line, but no separator or totals
            header_lines = [line for line in lines if "Words" in line and "Size" in line]
            separator_lines = [line for line in lines if line.strip().startswith("---")]
            total_lines = [line for line in lines if "TOTAL" in line]

            assert len(header_lines) >= 1  # Header should be present
            assert len(separator_lines) == 0  # No separator for single item
            assert len(total_lines) == 0  # No totals for single item

    def test_totals_only_when_multiple_items_tree(self):
        """Verify totals only shown when ≥2 data rows in tree mode."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            (tmppath / "single.txt").write_text("hello world")

            code, out = run_cli([str(tmppath), "--tree"])
            assert code == 0
            lines = out.strip().splitlines()

            # Should have header + 1 data line, but no separator or totals
            header_lines = [line for line in lines if "Words" in line and "Size" in line]
            separator_lines = [line for line in lines if line.strip().startswith("---")]
            total_lines = [line for line in lines if "TOTAL" in line]

            assert len(header_lines) >= 1  # Header should be present
            assert len(separator_lines) == 0  # No separator for single item
            assert len(total_lines) == 0  # No totals for single item

    def test_skip_header_flag_flat(self):
        """Test --skip-header flag in flat mode."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            (tmppath / "file1.txt").write_text("hello world")
            (tmppath / "file2.txt").write_text("foo bar")

            code, out = run_cli([str(tmppath), "--skip-header", "--max-depth", "1"])
            assert code == 0
            lines = out.strip().splitlines()

            # Should not have header line
            header_lines = [line for line in lines if "Words" in line and "Size" in line]
            assert len(header_lines) == 0

    def test_skip_header_flag_tree(self):
        """Test --skip-header flag in tree mode."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            (tmppath / "file1.txt").write_text("hello world")
            (tmppath / "file2.txt").write_text("foo bar")

            code, out = run_cli([str(tmppath), "--tree", "--skip-header", "--max-depth", "1"])
            assert code == 0
            lines = out.strip().splitlines()

            # Should not have header line
            header_lines = [line for line in lines if "Words" in line and "Size" in line]
            assert len(header_lines) == 0

    def test_skip_totals_flag_flat(self):
        """Test --skip-totals flag in flat mode."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            (tmppath / "file1.txt").write_text("hello world")
            (tmppath / "file2.txt").write_text("foo bar")

            code, out = run_cli([str(tmppath), "--skip-totals", "--max-depth", "1"])
            assert code == 0
            lines = out.strip().splitlines()

            # Should not have separator or totals
            separator_lines = [line for line in lines if line.strip().startswith("---")]
            total_lines = [line for line in lines if "TOTAL" in line]

            assert len(separator_lines) == 0
            assert len(total_lines) == 0

    def test_skip_totals_flag_tree(self):
        """Test --skip-totals flag in tree mode."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            (tmppath / "file1.txt").write_text("hello world")
            (tmppath / "file2.txt").write_text("foo bar")

            code, out = run_cli([str(tmppath), "--tree", "--skip-totals", "--max-depth", "1"])
            assert code == 0
            lines = out.strip().splitlines()

            # Should not have separator or totals
            separator_lines = [line for line in lines if line.strip().startswith("---")]
            total_lines = [line for line in lines if "TOTAL" in line]

            assert len(separator_lines) == 0
            assert len(total_lines) == 0

    def test_date_mode_adaptation_headers(self):
        """Test headers adapt to --date none."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            (tmppath / "file1.txt").write_text("hello world")
            (tmppath / "file2.txt").write_text("foo bar")

            # With date
            code_with_date, out_with_date = run_cli([str(tmppath), "--max-depth", "1"])
            # Without date
            code_no_date, out_no_date = run_cli([str(tmppath), "--date", "none", "--max-depth", "1"])

            assert code_with_date == 0 and code_no_date == 0

            # Headers should be different
            with_date_lines = out_with_date.strip().splitlines()
            no_date_lines = out_no_date.strip().splitlines()

            # With date should have "Modified" column
            assert "Modified" in with_date_lines[0]
            # Without date should not have "Modified" column
            assert "Modified" not in no_date_lines[0]

    def test_column_alignment_consistency(self):
        """Verify consistent alignment between headers/data/totals."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            (tmppath / "file1.txt").write_text("hello world")
            (tmppath / "file2.txt").write_text("foo bar baz")

            code, out = run_cli([str(tmppath), "--max-depth", "1"])
            assert code == 0
            lines = out.strip().splitlines()

            # Find header, data, and totals lines
            header_line = None
            separator_line = None
            totals_line = None

            for line in lines:
                if "Words" in line and "Size" in line:
                    header_line = line
                elif line.strip().startswith("---"):
                    separator_line = line
                elif "TOTAL" in line:
                    totals_line = line

            assert header_line is not None
            assert separator_line is not None
            assert totals_line is not None

            # Check alignment - all should have the same number of columns
            header_parts = header_line.split()
            totals_parts = totals_line.split()

            # Header should have same number of parts as totals (minus the TOTAL label difference)
            assert len(header_parts) == len(totals_parts)

    def test_totals_calculation_accuracy(self):
        """Test totals are calculated correctly."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            # File with 2 words, 8 bytes
            (tmppath / "file1.txt").write_text("hi there")
            # File with 2 words, 11 bytes
            (tmppath / "file2.txt").write_text("hello world")

            code, out = run_cli([str(tmppath), "--max-depth", "1"])
            assert code == 0
            lines = out.strip().splitlines()

            # Find totals line
            totals_line = None
            for line in lines:
                if "TOTAL" in line:
                    totals_line = line
                    break

            assert totals_line is not None
            parts = totals_line.split()

            # Should have word count "4" (2 + 2) in first position
            assert parts[0] == "4"
            # Should have size > 0 in second position
            assert int(parts[1]) > 0

    def test_empty_directory_behavior(self):
        """Test behavior with empty directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            # Leave directory empty

            code, out = run_cli([str(tmppath)])
            assert code == 0
            lines = out.strip().splitlines()

            # Should have header but no data lines, no totals
            header_lines = [line for line in lines if "Words" in line and "Size" in line]
            separator_lines = [line for line in lines if line.strip().startswith("---")]
            total_lines = [line for line in lines if "TOTAL" in line]

            assert len(header_lines) >= 1  # Header should be present
            # Should not have separator or totals since no data lines
            assert len(separator_lines) == 0
            assert len(total_lines) == 0

    def test_directory_with_subdirectories(self):
        """Test headers/totals with nested directories."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            subdir = tmppath / "subdir"
            subdir.mkdir()
            (tmppath / "file1.txt").write_text("hello world")
            (subdir / "file2.txt").write_text("foo bar")

            code_flat, out_flat = run_cli([str(tmppath), "--max-depth", "1"])
            code_tree, out_tree = run_cli([str(tmppath), "--max-depth", "1", "--tree"])

            assert code_flat == 0 and code_tree == 0

            # Both should have headers and totals
            flat_lines = out_flat.strip().splitlines()
            tree_lines = out_tree.strip().splitlines()

            flat_headers = [line for line in flat_lines if "Words" in line and "Size" in line]
            tree_headers = [line for line in tree_lines if "Words" in line and "Size" in line]

            assert len(flat_headers) >= 1
            assert len(tree_headers) >= 1

    def test_tree_mode_structure_with_headers(self):
        """Test that tree structure is preserved with headers."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            subdir = tmppath / "subdir"
            subdir.mkdir()
            (tmppath / "file1.txt").write_text("hello world")
            (subdir / "file2.txt").write_text("foo bar")

            code, out = run_cli([str(tmppath), "--tree", "--max-depth", "2"])
            assert code == 0
            lines = out.strip().splitlines()

            # Should have header first
            assert "Words" in lines[0]

            # Should have tree structure after header
            tree_lines = lines[1:]  # Skip header
            tree_content = "\n".join(tree_lines)

            # Should contain tree characters
            assert "├──" in tree_content or "└──" in tree_content
            # Should contain directory names with slashes
            assert "/" in tree_content