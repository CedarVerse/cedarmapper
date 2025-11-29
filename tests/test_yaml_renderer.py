"""Tests for enhanced YAML renderer functionality."""

import tempfile
from pathlib import Path

from cedarmapper.core.model import FileInfo
from cedarmapper.extract.content import ExtractionCriteria, SelectionStrategy
from cedarmapper.render.yaml import (
    render_extracted_json,
    render_extracted_markdown,
    render_extracted_yaml,
)


class TestYAMLRenderer:
    """Test enhanced YAML renderer functions."""

    def test_render_extracted_yaml_basic(self):
        """Test basic extracted content YAML rendering."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create test FileInfo with content
            file_info = FileInfo(
                path=tmppath / "test.py",
                size_bytes=100,
                word_count=20,
                is_binary=False,
                content_preview="def hello():\n    print('Hello, World!')",
                token_estimate=25,
                importance_score=5.0,
            )

            # Create criteria
            criteria = ExtractionCriteria(strategy=SelectionStrategy.WORD_COUNT, limit=1)

            output = render_extracted_yaml(
                [file_info], tmppath, "word_count", criteria, include_structure=False
            )

            # Should contain YAML front matter and content
            assert "metadata:" in output
            assert "repository_structure:" in output
            assert "content_files:" in output
            assert "test.py" in output
            assert "content_preview:" in output
            assert "token_estimate:" in output
            assert "importance_score:" in output

    def test_render_extracted_yaml_with_structure(self):
        """Test extracted content YAML rendering with structure analysis."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create test FileInfo with structure analysis
            file_info = FileInfo(
                path=tmppath / "test.py",
                size_bytes=150,
                word_count=30,
                is_binary=False,
                content_preview="def hello(): pass\nclass MyClass: pass",
                token_estimate=35,
                importance_score=7.5,
                function_count=2,
                class_count=1,
                import_count=0,
                functions=["hello", "__init__"],
                classes=["MyClass"],
                imports=[],
            )

            criteria = ExtractionCriteria(
                strategy=SelectionStrategy.IMPORTANCE, limit=1, include_structure=True
            )

            output = render_extracted_yaml(
                [file_info], tmppath, "importance", criteria, include_structure=True
            )

            # Should include structure analysis fields
            assert "function_count:" in output
            assert "class_count:" in output
            assert "import_count:" in output
            assert "functions:" in output
            assert "classes:" in output
            assert "imports:" in output
            assert "hello" in output
            assert "MyClass" in output

    def test_render_extracted_yaml_multiple_files(self):
        """Test extracted content YAML rendering with multiple files."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create multiple FileInfo objects
            files = [
                FileInfo(
                    path=tmppath / "file1.py",
                    size_bytes=50,
                    word_count=10,
                    is_binary=False,
                    content_preview="def func1(): pass",
                    token_estimate=12,
                    importance_score=3.0,
                ),
                FileInfo(
                    path=tmppath / "file2.py",
                    size_bytes=75,
                    word_count=15,
                    is_binary=False,
                    content_preview="def func2(): pass\nclass Test: pass",
                    token_estimate=20,
                    importance_score=5.0,
                ),
            ]

            criteria = ExtractionCriteria(strategy=SelectionStrategy.WORD_COUNT, limit=2)

            output = render_extracted_yaml(
                files, tmppath, "word_count", criteria, include_structure=False
            )

            # Should include both files
            assert "file1.py" in output
            assert "file2.py" in output
            assert "total_files_extracted: 2" in output

    def test_render_extracted_json_basic(self):
        """Test basic extracted content JSON rendering."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            file_info = FileInfo(
                path=tmppath / "test.js",
                size_bytes=80,
                word_count=15,
                is_binary=False,
                content_preview="function hello() { console.log('Hi'); }",
                token_estimate=18,
                importance_score=4.0,
            )

            criteria = ExtractionCriteria(strategy=SelectionStrategy.FILE_SIZE, limit=1)

            output = render_extracted_json(
                [file_info], tmppath, "file_size", criteria, include_structure=False
            )

            # Should be valid JSON
            import json

            data = json.loads(output)

            assert "metadata" in data
            assert "repository_structure" in data
            assert "content_files" in data
            assert len(data["content_files"]) == 1

            file_data = data["content_files"][0]
            assert file_data["name"] == "test.js"
            assert file_data["size_bytes"] == 80
            assert file_data["word_count"] == 15
            assert file_data["content_preview"] is not None

    def test_render_extracted_json_with_structure(self):
        """Test extracted content JSON rendering with structure analysis."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            file_info = FileInfo(
                path=tmppath / "complex.py",
                size_bytes=200,
                word_count=40,
                is_binary=False,
                content_preview="def func1(): pass\nclass MyClass:\n    def method(self): pass",
                token_estimate=45,
                importance_score=8.0,
                function_count=3,
                class_count=1,
                import_count=2,
                functions=["func1", "method", "__init__"],
                classes=["MyClass"],
                imports=["os", "sys"],
            )

            criteria = ExtractionCriteria(
                strategy=SelectionStrategy.IMPORTANCE, limit=1, include_structure=True
            )

            output = render_extracted_json(
                [file_info], tmppath, "importance", criteria, include_structure=True
            )

            # Should be valid JSON with structure
            import json

            data = json.loads(output)

            file_data = data["content_files"][0]
            assert file_data["function_count"] == 3
            assert file_data["class_count"] == 1
            assert file_data["import_count"] == 2
            assert file_data["functions"] == ["func1", "method", "__init__"]
            assert file_data["classes"] == ["MyClass"]
            assert file_data["imports"] == ["os", "sys"]

    def test_render_extracted_markdown_basic(self):
        """Test basic extracted content Markdown rendering."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            files = [
                FileInfo(
                    path=tmppath / "readme.md",
                    size_bytes=100,
                    word_count=20,
                    is_binary=False,
                    token_estimate=25,
                    importance_score=6.0,
                    content_preview="# Project Documentation\n\nThis is a test project.",
                ),
                FileInfo(
                    path=tmppath / "main.py",
                    size_bytes=150,
                    word_count=30,
                    is_binary=False,
                    token_estimate=35,
                    importance_score=7.0,
                    content_preview="def main():\n    print('Hello, World!')",
                ),
            ]

            criteria = ExtractionCriteria(strategy=SelectionStrategy.IMPORTANCE, limit=2)

            output = render_extracted_markdown(
                files, tmppath, "importance", criteria, include_structure=False
            )

            # Should be Markdown format
            assert "# CedarMapper Content Extraction" in output
            assert "## Extracted Files" in output
            assert "**Strategy:** importance" in output
            assert "**Files Extracted:** 2" in output
            assert "| File | Path | Words | Size | Tokens | Binary |" in output
            assert "readme.md" in output
            assert "main.py" in output

    def test_render_extracted_markdown_with_structure(self):
        """Test extracted content Markdown rendering with structure."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            file_info = FileInfo(
                path=tmppath / "analysis.py",
                size_bytes=300,
                word_count=50,
                is_binary=False,
                token_estimate=60,
                importance_score=9.0,
                function_count=5,
                class_count=2,
                import_count=3,
                content_preview="def analyze(): pass\nclass Analyzer: pass",
            )

            criteria = ExtractionCriteria(
                strategy=SelectionStrategy.FUNCTION_COUNT, limit=1, include_structure=True
            )

            output = render_extracted_markdown(
                [file_info], tmppath, "function_count", criteria, include_structure=True
            )

            # Should include structure information in table
            assert "analysis.py" in output
            assert "| Functions | Classes | Imports |" in output
            assert "5" in output  # function count
            assert "2" in output  # class count
            assert "3" in output  # import count

    def test_render_extracted_markdown_content_previews(self):
        """Test Markdown rendering with content previews."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Small file to trigger content preview
            file_info = FileInfo(
                path=tmppath / "small.py",
                size_bytes=50,
                word_count=10,
                is_binary=False,
                token_estimate=12,
                importance_score=4.0,
                content_preview="def hello():\n    print('Hello!')",
            )

            criteria = ExtractionCriteria(strategy=SelectionStrategy.WORD_COUNT, limit=1)

            output = render_extracted_markdown(
                [file_info], tmppath, "word_count", criteria, include_structure=False
            )

            # Should include content preview section
            assert "## Content Previews" in output
            assert "### 1. small.py" in output
            assert "```" in output
            assert "def hello():" in output

    def test_render_extracted_with_error_files(self):
        """Test rendering with files that have errors."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            file_info = FileInfo(
                path=tmppath / "error.py",
                size_bytes=0,
                word_count=None,
                is_binary=False,
                error="Permission denied",
            )

            criteria = ExtractionCriteria(strategy=SelectionStrategy.WORD_COUNT, limit=1)

            # Test YAML format
            yaml_output = render_extracted_yaml(
                [file_info], tmppath, "word_count", criteria, include_structure=False
            )
            assert "error:" in yaml_output
            assert "Permission denied" in yaml_output

            # Test JSON format
            json_output = render_extracted_json(
                [file_info], tmppath, "word_count", criteria, include_structure=False
            )
            import json

            data = json.loads(json_output)
            assert data["content_files"][0]["error"] == "Permission denied"

    def test_render_extracted_with_binary_files(self):
        """Test rendering with binary files."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            binary_info = FileInfo(
                path=tmppath / "binary.bin",
                size_bytes=1024,
                word_count=None,
                is_binary=True,
                token_estimate=None,
            )

            criteria = ExtractionCriteria(
                strategy=SelectionStrategy.FILE_SIZE, limit=1, include_binary=True
            )

            output = render_extracted_yaml(
                [binary_info], tmppath, "file_size", criteria, include_structure=False
            )

            assert "binary.bin" in output
            assert "is_binary: true" in output
            assert "word_count:" not in output  # Binary files shouldn't have word counts

    def test_render_extracted_metadata_completeness(self):
        """Test that all required metadata is included in output."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            file_info = FileInfo(
                path=tmppath / "complete.py",
                size_bytes=250,
                word_count=45,
                is_binary=False,
                content_preview="Complete file content",
                token_estimate=55,
                importance_score=8.5,
            )

            criteria = ExtractionCriteria(
                strategy=SelectionStrategy.WORD_COUNT,
                limit=1,
                max_content_length=10000,
                include_binary=False,
                file_patterns=["*.py"],
                include_structure=False,
            )

            yaml_output = render_extracted_yaml(
                [file_info], tmppath, "word_count", criteria, include_structure=False
            )

            # Check metadata completeness
            assert "command:" in yaml_output
            assert "timestamp:" in yaml_output
            assert "root_path:" in yaml_output
            assert "extraction_strategy:" in yaml_output
            assert "selection_limit:" in yaml_output
            assert "include_structure:" in yaml_output
            assert "total_files_extracted:" in yaml_output
            assert "max_content_length:" in yaml_output
            assert "include_binary_files:" in yaml_output
            assert "file_patterns:" in yaml_output
            assert "total_tokens:" in yaml_output

    def test_render_extracted_empty_file_list(self):
        """Test rendering with empty file list."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            criteria = ExtractionCriteria(strategy=SelectionStrategy.WORD_COUNT, limit=0)

            yaml_output = render_extracted_yaml(
                [], tmppath, "word_count", criteria, include_structure=False
            )

            # Should still have proper structure but empty files
            assert "metadata:" in yaml_output
            assert "repository_structure:" in yaml_output
            assert "content_files: []" in yaml_output
            assert "total_files_extracted: 0" in yaml_output
            assert "total_tokens: 0" in yaml_output
