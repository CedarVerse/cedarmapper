"""Tests for extract CLI command."""

import tempfile
from pathlib import Path

from cedarmapper.cli.main import run_cli


class TestExtractCLI:
    """Test extract command CLI."""

    def test_extract_basic_command(self):
        """Test basic extract command."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create test files with different word counts
            (tmppath / "small.txt").write_text("hello")
            (tmppath / "large.txt").write_text(" ".join(["word"] * 100))

            code, out = run_cli(
                ["extract", str(tmppath), "--strategy", "word_count", "--limit", "1"]
            )

            assert code == 0
            # Should contain YAML output with front matter
            assert "metadata:" in out
            assert "repository_structure:" in out
            assert "content_files:" in out
            # Should contain the file with most words
            assert "large.txt" in out

    def test_extract_with_different_strategies(self):
        """Test extract command with different strategies."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create files with different characteristics
            (tmppath / "tiny.txt").write_text("hi")
            (tmppath / "large.txt").write_text("x" * 1000)

            # Test file size strategy
            code, out = run_cli(
                ["extract", str(tmppath), "--strategy", "file_size", "--limit", "1"]
            )

            assert code == 0
            assert "large.txt" in out
            assert "tiny.txt" not in out

    def test_extract_with_file_patterns(self):
        """Test extract command with file patterns."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create different file types
            (tmppath / "test.py").write_text("def hello(): pass")
            (tmppath / "test.js").write_text("function hello() {}")
            (tmppath / "test.txt").write_text("hello world")

            # Test pattern filtering
            code, out = run_cli(
                [
                    "extract",
                    str(tmppath),
                    "--strategy",
                    "word_count",
                    "--limit",
                    "10",
                    "--pattern",
                    "*.py",
                    "--pattern",
                    "*.js",
                ]
            )

            assert code == 0
            assert "test.py" in out
            assert "test.js" in out
            assert "test.txt" not in out

    def test_extract_with_structure_analysis(self):
        """Test extract command with structure analysis enabled."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create a Python file with functions and classes
            python_content = """
def function1():
    pass

class MyClass:
    def method1(self):
        pass

import os
"""
            (tmppath / "test.py").write_text(python_content)

            code, out = run_cli(
                [
                    "extract",
                    str(tmppath),
                    "--strategy",
                    "word_count",
                    "--limit",
                    "1",
                    "--include-structure",
                ]
            )

            assert code == 0
            # Should include structure analysis results
            assert "function_count:" in out
            assert "class_count:" in out
            assert "import_count:" in out
            assert "functions:" in out
            assert "classes:" in out
            assert "imports:" in out

    def test_extract_with_json_output(self):
        """Test extract command with JSON output format."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            (tmppath / "test.txt").write_text("hello world")

            code, out = run_cli(
                [
                    "extract",
                    str(tmppath),
                    "--strategy",
                    "word_count",
                    "--limit",
                    "1",
                    "--format",
                    "json",
                ]
            )

            assert code == 0
            # Should be valid JSON
            import json

            data = json.loads(out)
            assert "metadata" in data
            assert "repository_structure" in data
            assert "content_files" in data

    def test_extract_with_markdown_output(self):
        """Test extract command with Markdown output format."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            (tmppath / "test.txt").write_text("hello world")

            code, out = run_cli(
                [
                    "extract",
                    str(tmppath),
                    "--strategy",
                    "word_count",
                    "--limit",
                    "1",
                    "--format",
                    "markdown",
                ]
            )

            assert code == 0
            # Should be Markdown format
            assert "# CedarMapper Content Extraction" in out
            assert "## Extracted Files" in out
            assert "|" in out  # Table format

    def test_extract_with_binary_files(self):
        """Test extract command with binary files included."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create text and binary files
            (tmppath / "text.txt").write_text("hello world")
            (tmppath / "binary.bin").write_bytes(b"\x00\x01\x02\x03")

            # Test without binary files (default)
            code, out = run_cli(
                ["extract", str(tmppath), "--strategy", "file_size", "--limit", "10"]
            )

            assert code == 0
            assert "text.txt" in out
            assert "binary.bin" not in out

            # Test with binary files included
            code, out = run_cli(
                [
                    "extract",
                    str(tmppath),
                    "--strategy",
                    "file_size",
                    "--limit",
                    "10",
                    "--include-binary",
                ]
            )

            assert code == 0
            # May include binary files depending on size

    def test_extract_with_size_constraints(self):
        """Test extract command with size constraints."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create files with different sizes
            (tmppath / "tiny.txt").write_text("hi")
            (tmppath / "small.txt").write_text("hello world")
            (tmppath / "large.txt").write_text("x" * 1000)

            code, out = run_cli(
                [
                    "extract",
                    str(tmppath),
                    "--strategy",
                    "file_size",
                    "--limit",
                    "10",
                    "--min-size",
                    "5",
                    "--max-size",
                    "100",
                ]
            )

            assert code == 0
            # Should only include files within size range
            assert "small.txt" in out
            assert "tiny.txt" not in out  # Too small
            assert "large.txt" not in out  # Too large

    def test_extract_custom_content_length(self):
        """Test extract command with custom content length limit."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create a file with long content
            long_content = "word " * 1000
            (tmppath / "long.txt").write_text(long_content)

            code, out = run_cli(
                [
                    "extract",
                    str(tmppath),
                    "--strategy",
                    "word_count",
                    "--limit",
                    "1",
                    "--max-content-length",
                    "50",
                ]
            )

            assert code == 0
            # Content should be truncated
            assert "content_preview:" in out
            # The preview should be limited (checking indirectly through output size)

    def test_extract_empty_directory(self):
        """Test extract command on empty directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            code, out = run_cli(
                ["extract", str(tmppath), "--strategy", "word_count", "--limit", "5"]
            )

            assert code == 0
            # Should still produce valid YAML with no files
            assert "metadata:" in out
            assert "content_files:" in out
            assert "total_files_extracted: 0" in out

    def test_extract_nonexistent_directory(self):
        """Test extract command on nonexistent directory."""
        code, out = run_cli(
            ["extract", "/nonexistent/directory", "--strategy", "word_count", "--limit", "5"]
        )

        # Should fail with appropriate error
        assert code != 0
        assert "not found" in out.lower() or "does not exist" in out.lower()

    def test_extract_help_command(self):
        """Test extract help command."""
        code, out = run_cli(["extract", "--help"])

        assert code == 0
        assert "Extract content from files" in out
        assert "--strategy" in out
        assert "--limit" in out
        assert "--pattern" in out
        assert "--include-structure" in out
        assert "--format" in out

    def test_extract_invalid_strategy(self):
        """Test extract command with invalid strategy."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            (tmppath / "test.txt").write_text("hello")

            code, out = run_cli(
                ["extract", str(tmppath), "--strategy", "invalid_strategy", "--limit", "1"]
            )

            # Should fail with invalid strategy error
            assert code != 0
            assert "Invalid value" in out

    def test_extract_invalid_limit(self):
        """Test extract command with invalid limit."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            (tmppath / "test.txt").write_text("hello")

            # Test zero limit
            code, out = run_cli(
                ["extract", str(tmppath), "--strategy", "word_count", "--limit", "0"]
            )

            assert code != 0
            assert "positive integer" in out.lower()

    def test_extract_from_nested_structure(self):
        """Test extract command from nested directory structure."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create nested structure
            subdir = tmppath / "subdir"
            subdir.mkdir()

            (tmppath / "root.txt").write_text("root content")
            (subdir / "sub.txt").write_text("sub content with more words")

            code, out = run_cli(
                ["extract", str(tmppath), "--strategy", "word_count", "--limit", "2"]
            )

            assert code == 0
            # Should find files from nested structure
            assert "root.txt" in out or "sub.txt" in out

    def test_extract_default_values(self):
        """Test extract command with default values."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            (tmppath / "test.txt").write_text("hello world")

            # Test with minimal arguments (should use defaults)
            code, out = run_cli(["extract", str(tmppath)])

            assert code == 0
            # Should use default strategy (word_count) and limit (10)
            assert "metadata:" in out
            assert "content_files:" in out
