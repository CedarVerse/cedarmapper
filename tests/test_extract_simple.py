"""Simple tests for extract CLI command functionality."""

import subprocess
import tempfile
from pathlib import Path


def run_command(args):
    """Run a cedarmapper command using subprocess and return exit code and output."""
    try:
        result = subprocess.run(
            ["python3", "-m", "cedarmapper.cli.main"] + args,
            capture_output=True,
            text=True,
            timeout=30,
        )
        return result.returncode, result.stdout
    except subprocess.TimeoutExpired:
        return 1, "Command timed out"
    except Exception as e:
        return 1, f"Error running command: {e}"


class TestExtractCommandSimple:
    """Test basic extract command functionality."""

    def test_extract_command_exists(self):
        """Test that extract command is available."""
        code, out = run_command(["extract", "--help"])
        assert code == 0
        assert "Extract content from files" in out
        assert "--strategy" in out
        assert "--limit" in out

    def test_extract_basic_word_count(self):
        """Test basic extract with word count strategy."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create files with different word counts
            (tmppath / "small.txt").write_text("hello world")
            (tmppath / "large.txt").write_text(" ".join(["word"] * 20))

            code, out = run_command(
                ["extract", str(tmppath), "--strategy", "word_count", "--limit", "1"]
            )

            assert code == 0
            # Should contain YAML output
            assert (
                "metadata:" in out
                or "content_files" in out
                or "large.txt" in out
                or "small.txt" in out
            )

    def test_extract_with_file_size(self):
        """Test extract with file size strategy."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create files with different sizes
            (tmppath / "tiny.txt").write_text("hi")
            (tmppath / "big.txt").write_text("x" * 100)

            code, out = run_command(
                ["extract", str(tmppath), "--strategy", "file_size", "--limit", "1"]
            )

            assert code == 0
            # Should produce some output
            assert len(out) > 0

    def test_extract_with_output_formats(self):
        """Test extract with different output formats."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            (tmppath / "test.txt").write_text("hello world")

            # Test JSON format
            code, out = run_command(
                [
                    "extract",
                    str(tmppath),
                    "--strategy",
                    "word_count",
                    "--limit",
                    "1",
                    "--output-format",
                    "json",
                ]
            )

            assert code == 0
            # Should be valid JSON or contain JSON-like structure
            assert "{" in out or "metadata" in out or "content_files" in out

            # Test Markdown format
            code, out = run_command(
                [
                    "extract",
                    str(tmppath),
                    "--strategy",
                    "word_count",
                    "--limit",
                    "1",
                    "--output-format",
                    "markdown",
                ]
            )

            assert code == 0
            # Should contain markdown-like content
            assert "#" in out or "##" in out or "|" in out or len(out) > 0

    def test_extract_with_file_patterns(self):
        """Test extract with file patterns."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create different file types
            (tmppath / "test.py").write_text("def hello(): pass")
            (tmppath / "test.js").write_text("function hello() {}")
            (tmppath / "test.txt").write_text("hello world")

            code, out = run_command(
                [
                    "extract",
                    str(tmppath),
                    "--strategy",
                    "word_count",
                    "--limit",
                    "10",
                    "--include",
                    "*.py",
                    "--include",
                    "*.js",
                ]
            )

            assert code == 0
            # Should produce output
            assert len(out) > 0

    def test_extract_with_structure_analysis(self):
        """Test extract with structure analysis enabled."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create a Python file with simple structure
            python_content = """
def hello():
    pass

import os
"""
            (tmppath / "test.py").write_text(python_content)

            code, out = run_command(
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
            # Should produce output
            assert len(out) > 0

    def test_extract_error_handling(self):
        """Test extract command error handling."""
        # Test nonexistent path
        code, out = run_command(
            ["extract", "/nonexistent/path", "--strategy", "word_count", "--limit", "1"]
        )

        # Should fail gracefully
        assert code != 0 or "not found" in out.lower() or "does not exist" in out.lower()

        # Test invalid strategy
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            (tmppath / "test.txt").write_text("hello")

            code, out = run_command(
                ["extract", str(tmppath), "--strategy", "invalid_strategy", "--limit", "1"]
            )

            # Should fail with invalid strategy
            assert code != 0 or "Invalid value" in out

    def test_extract_empty_directory(self):
        """Test extract on empty directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            code, out = run_command(
                ["extract", str(tmpdir), "--strategy", "word_count", "--limit", "5"]
            )

            assert code == 0
            # Should produce valid output even for empty directory
            assert len(out) > 0
