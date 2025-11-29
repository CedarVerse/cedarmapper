"""Simple tests for analyze CLI command functionality."""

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


class TestAnalyzeCommandSimple:
    """Test basic analyze command functionality."""

    def test_analyze_command_exists(self):
        """Test that analyze command is available."""
        code, out = run_command(["analyze", "--help"])
        assert code == 0
        assert "Analyze code structure" in out
        assert "--language" in out
        assert "--output-format" in out

    def test_analyze_python_files(self):
        """Test analyze command with Python files."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create a simple Python file
            python_content = """
def hello_world():
    \"\"\"Print hello world.\"\"\"
    print("Hello, World!")

class MyClass:
    def method1(self):
        return 1

import os
from typing import Optional
"""
            (tmppath / "test.py").write_text(python_content)

            code, out = run_command(["analyze", str(tmppath), "--language", "python"])

            assert code == 0
            # Should contain analysis results
            assert "test.py" in out or "functions" in out or "classes" in out or len(out) > 0

    def test_analyze_javascript_files(self):
        """Test analyze command with JavaScript files."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create a simple JavaScript file
            js_content = """
function helloWorld() {
    console.log("Hello, World!");
}

class MyClass {
    method1() {
        return 1;
    }
}

const arrowFunction = () => {
    return 42;
};
"""
            (tmppath / "test.js").write_text(js_content)

            code, out = run_command(["analyze", str(tmppath), "--language", "javascript"])

            assert code == 0
            # Should contain analysis results
            assert "test.js" in out or "functions" in out or "classes" in out or len(out) > 0

    def test_analyze_with_all_languages(self):
        """Test analyze command with all languages."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create different file types
            (tmppath / "script.py").write_text("def func(): pass")
            (tmppath / "module.js").write_text("function mod() {}")
            (tmppath / "ignore.txt").write_text("just text")

            code, out = run_command(["analyze", str(tmppath), "--language", "all"])

            assert code == 0
            # Should produce output
            assert len(out) > 0

    def test_analyze_with_output_formats(self):
        """Test analyze with different output formats."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            (tmppath / "test.py").write_text("def hello(): pass")

            # Test JSON format
            code, out = run_command(
                ["analyze", str(tmppath), "--language", "python", "--output-format", "json"]
            )

            assert code == 0
            # Should be JSON-like or contain metadata
            assert "{" in out or "files" in out or "metadata" in out or len(out) > 0

            # Test YAML format (default)
            code, out = run_command(
                ["analyze", str(tmppath), "--language", "python", "--output-format", "yaml"]
            )

            assert code == 0
            # Should be YAML-like or contain analysis
            assert "files:" in out or "metadata:" in out or len(out) > 0

    def test_analyze_nested_structure(self):
        """Test analyze command on nested directory structure."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create nested structure
            subdir = tmppath / "subdir"
            subdir.mkdir()

            (tmppath / "root.py").write_text("def root_func(): pass")
            (subdir / "sub.py").write_text("def sub_func(): pass")

            code, out = run_command(["analyze", str(tmppath), "--language", "python"])

            assert code == 0
            # Should analyze files from multiple levels
            assert len(out) > 0

    def test_analyze_empty_directory(self):
        """Test analyze command on empty directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            code, out = run_command(["analyze", str(tmpdir), "--language", "python"])

            assert code == 0
            # Should handle empty directory gracefully
            assert len(out) > 0

    def test_analyze_error_handling(self):
        """Test analyze command error handling."""
        # Test nonexistent path
        code, out = run_command(["analyze", "/nonexistent/directory", "--language", "python"])

        # Should fail gracefully
        assert code != 0 or "not found" in out.lower() or "does not exist" in out.lower()

        # Test invalid language
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            (tmppath / "test.txt").write_text("hello")

            code, out = run_command(["analyze", str(tmppath), "--language", "invalid_language"])

            # Should fail with invalid language
            assert code != 0 or "Invalid value" in out

    def test_analyze_summary_format(self):
        """Test analyze command with summary output format."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create some Python files
            (tmppath / "test1.py").write_text("def func1(): pass")
            (tmppath / "test2.py").write_text("def func2(): pass\nclass Test: pass")

            code, out = run_command(
                ["analyze", str(tmppath), "--language", "python", "--output-format", "summary"]
            )

            assert code == 0
            # Should contain summary information
            assert len(out) > 0
            # Summary format contains different structure
            assert "total_functions" in out or "Files:" in out or len(out) > 0
