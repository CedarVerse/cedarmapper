"""Tests for analyze CLI command."""

import tempfile
from pathlib import Path

from cedarmapper.cli.main import run_cli


class TestAnalyzeCLI:
    """Test analyze command CLI."""

    def test_analyze_basic_command(self):
        """Test basic analyze command."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create a Python file
            python_content = """
def hello():
    print("Hello")

class MyClass:
    def method(self):
        return 1
"""
            (tmppath / "test.py").write_text(python_content)

            code, out = run_cli(["analyze", str(tmppath), "--language", "python"])

            assert code == 0
            # Should contain analysis results
            assert "test.py" in out
            assert "functions:" in out
            assert "classes:" in out
            assert "imports:" in out

    def test_analyze_python_file(self):
        """Test analyzing Python files."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create Python files with different structures
            simple_py = """
def simple_function():
    pass

import os
"""
            complex_py = """
def func1():
    pass

def func2():
    pass

class TestClass:
    def method1(self):
        pass

import sys
from typing import Optional
"""
            (tmppath / "simple.py").write_text(simple_py)
            (tmppath / "complex.py").write_text(complex_py)

            code, out = run_cli(["analyze", str(tmppath), "--language", "python"])

            assert code == 0
            # Should show analysis for both files
            assert "simple.py" in out
            assert "complex.py" in out
            # Complex file should show more functions/classes
            assert "func1" in out
            assert "func2" in out
            assert "TestClass" in out

    def test_analyze_javascript_file(self):
        """Test analyzing JavaScript files."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create JavaScript files
            js_content = """
function helloWorld() {
    console.log("Hello");
}

class MyClass {
    constructor() {
        this.value = 0;
    }
}

const arrowFunction = () => {
    return 42;
};

import { something } from './module';
const fs = require('fs');
"""
            (tmppath / "test.js").write_text(js_content)

            code, out = run_cli(["analyze", str(tmppath), "--language", "javascript"])

            assert code == 0
            # Should show JavaScript analysis
            assert "test.js" in out
            assert "helloWorld" in out
            assert "MyClass" in out

    def test_analyze_with_file_patterns(self):
        """Test analyze command with file patterns."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create different file types
            (tmppath / "script.py").write_text("def func(): pass")
            (tmppath / "module.js").write_text("function mod() {}")
            (tmppath / "ignore.txt").write_text("just text")

            code, out = run_cli(
                ["analyze", str(tmppath), "--language", "python", "--pattern", "*.py"]
            )

            assert code == 0
            # Should only analyze Python files
            assert "script.py" in out
            assert "module.js" not in out
            assert "ignore.txt" not in out

    def test_analyze_with_sort_by_complexity(self):
        """Test analyze command with complexity sorting."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create files with different complexity
            simple_py = "def simple(): pass"
            complex_py = """
def func1(): pass
def func2(): pass
class ComplexClass:
    def method1(self): pass
    def method2(self): pass
"""
            (tmppath / "simple.py").write_text(simple_py)
            (tmppath / "complex.py").write_text(complex_py)

            code, out = run_cli(
                ["analyze", str(tmppath), "--language", "python", "--sort-by", "complexity"]
            )

            assert code == 0
            # Complex file should appear first (sorted by complexity descending)
            lines = out.splitlines()
            # Find the order of files in output
            simple_index = next((i for i, line in enumerate(lines) if "simple.py" in line), -1)
            complex_index = next((i for i, line in enumerate(lines) if "complex.py" in line), -1)
            # Complex should come before simple (higher index in output = earlier in analysis)
            assert complex_index < simple_index

    def test_analyze_with_min_functions(self):
        """Test analyze command with minimum functions filter."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create files with different function counts
            few_funcs = "def single(): pass"
            many_funcs = """
def func1(): pass
def func2(): pass
def func3(): pass
def func4(): pass
"""
            (tmppath / "few.py").write_text(few_funcs)
            (tmppath / "many.py").write_text(many_funcs)

            code, out = run_cli(
                ["analyze", str(tmppath), "--language", "python", "--min-functions", "3"]
            )

            assert code == 0
            # Should only show files with 3+ functions
            assert "many.py" in out
            assert "few.py" not in out

    def test_analyze_with_output_format(self):
        """Test analyze command with different output formats."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            (tmppath / "test.py").write_text("def hello(): pass")

            # Test JSON format
            code, out = run_cli(
                ["analyze", str(tmppath), "--language", "python", "--format", "json"]
            )

            assert code == 0
            import json

            data = json.loads(out)
            assert "files" in data
            assert "metadata" in data
            assert len(data["files"]) > 0
            assert "functions" in data["files"][0]

            # Test YAML format (default)
            code, out = run_cli(
                ["analyze", str(tmppath), "--language", "python", "--format", "yaml"]
            )

            assert code == 0
            assert "files:" in out
            assert "metadata:" in out

    def test_analyze_nested_structure(self):
        """Test analyze command on nested directory structure."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create nested structure
            subdir = tmppath / "subdir"
            subdir.mkdir()
            subsub = subdir / "deep"
            subsub.mkdir()

            (tmppath / "root.py").write_text("def root_func(): pass")
            (subdir / "sub.py").write_text("def sub_func(): pass")
            (subsub / "deep.py").write_text("def deep_func(): pass")

            code, out = run_cli(["analyze", str(tmppath), "--language", "python"])

            assert code == 0
            # Should analyze files from all levels
            assert "root.py" in out
            assert "sub.py" in out
            assert "deep.py" in out

    def test_analyze_empty_directory(self):
        """Test analyze command on empty directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            code, out = run_cli(["analyze", str(tmppath), "--language", "python"])

            assert code == 0
            # Should show no files analyzed
            assert "files:" in out
            assert "total_files_analyzed: 0" in out

    def test_analyze_nonexistent_directory(self):
        """Test analyze command on nonexistent directory."""
        code, out = run_cli(["analyze", "/nonexistent/directory", "--language", "python"])

        # Should fail with appropriate error
        assert code != 0
        assert "not found" in out.lower() or "does not exist" in out.lower()

    def test_analyze_help_command(self):
        """Test analyze help command."""
        code, out = run_cli(["analyze", "--help"])

        assert code == 0
        assert "Analyze code structure" in out
        assert "--language" in out
        assert "--pattern" in out
        assert "--sort-by" in out
        assert "--min-functions" in out
        assert "--format" in out

    def test_analyze_invalid_language(self):
        """Test analyze command with invalid language."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            (tmppath / "test.txt").write_text("hello")

            code, out = run_cli(["analyze", str(tmppath), "--language", "invalid_language"])

            # Should fail with invalid language error
            assert code != 0
            assert "Invalid value" in out

    def test_analyze_no_matching_files(self):
        """Test analyze command with no files matching criteria."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create files that don't match the pattern
            (tmppath / "test.txt").write_text("just text")
            (tmppath / "data.json").write_text("{}")

            code, out = run_cli(
                ["analyze", str(tmppath), "--language", "python", "--pattern", "*.py"]
            )

            assert code == 0
            # Should show no matching files
            assert "files:" in out
            assert "total_files_analyzed: 0" in out

    def test_analyze_with_multiple_patterns(self):
        """Test analyze command with multiple file patterns."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create files with different extensions
            (tmppath / "script.py").write_text("def func(): pass")
            (tmppath / "module.js").write_text("function mod() {}")
            (tmppath / "config.json").write_text("{}")
            (tmppath / "ignore.txt").write_text("text")

            code, out = run_cli(
                [
                    "analyze",
                    str(tmppath),
                    "--language",
                    "python",
                    "--pattern",
                    "*.py",
                    "--pattern",
                    "*.js",
                ]
            )

            assert code == 0
            # Should analyze both Python and JavaScript files
            assert "script.py" in out
            assert "module.js" in out
            assert "config.json" not in out
            assert "ignore.txt" not in out

    def test_analyze_with_statistics(self):
        """Test analyze command shows statistics."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create multiple Python files
            (tmppath / "file1.py").write_text("def func1(): pass")
            (tmppath / "file2.py").write_text("def func2(): pass\nclass Test: pass")

            code, out = run_cli(["analyze", str(tmppath), "--language", "python"])

            assert code == 0
            # Should include statistics
            assert "total_functions:" in out
            assert "total_classes:" in out
            assert "total_imports:" in out
            assert "total_files_analyzed:" in out
