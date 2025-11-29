"""Tests for content extraction module."""

import tempfile
from datetime import datetime
from pathlib import Path

from cedarmapper.core.model import DirInfo, FileInfo
from cedarmapper.extract.content import ContentExtractor, ExtractionCriteria, SelectionStrategy


def make_file_info(path, size_bytes, word_count=None, is_binary=False, **kwargs):
    """Helper to create FileInfo with required fields."""
    return FileInfo(
        path=Path(path),
        size_bytes=size_bytes,
        word_count=word_count,
        mtime=datetime.now(),
        is_binary=is_binary,
        **kwargs,
    )


class TestExtractionCriteria:
    """Test extraction criteria configuration."""

    def test_default_criteria(self):
        """Test default extraction criteria."""
        criteria = ExtractionCriteria()
        assert criteria.strategy == SelectionStrategy.WORD_COUNT
        assert criteria.limit == 10
        assert criteria.file_patterns == []
        assert criteria.include_binary is False
        assert criteria.min_size is None
        assert criteria.max_size is None
        assert criteria.since_date is None
        assert criteria.include_structure is False

    def test_custom_criteria(self):
        """Test custom extraction criteria."""
        criteria = ExtractionCriteria(
            strategy=SelectionStrategy.FILE_SIZE,
            limit=5,
            file_patterns=["*.py", "*.js"],
            include_binary=True,
            min_size=100,
            max_size=10000,
            since_date="2024-01-01",
            include_structure=True,
        )
        assert criteria.strategy == SelectionStrategy.FILE_SIZE
        assert criteria.limit == 5
        assert criteria.file_patterns == ["*.py", "*.js"]
        assert criteria.include_binary is True
        assert criteria.min_size == 100
        assert criteria.max_size == 10000
        assert criteria.since_date == "2024-01-01"
        assert criteria.include_structure is True


class TestContentExtractor:
    """Test content extraction functionality."""

    def test_extractor_initialization(self):
        """Test content extractor initialization."""
        extractor = ContentExtractor()
        assert extractor is not None

    def test_extract_files_by_word_count(self):
        """Test extracting files with highest word counts."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create files with different word counts
            (tmppath / "small.txt").write_text("hello world")
            (tmppath / "medium.txt").write_text("hello world test python code")
            (tmppath / "large.txt").write_text(" ".join(["word"] * 100))

            # Build directory structure
            from datetime import datetime

            root_dir = DirInfo(
                path=tmppath,
                size_bytes=511,
                word_count=108,
                mtime=datetime.now(),
                children=[
                    FileInfo(
                        path=tmppath / "small.txt",
                        size_bytes=11,
                        word_count=2,
                        mtime=datetime.now(),
                    ),
                    FileInfo(
                        path=tmppath / "medium.txt",
                        size_bytes=35,
                        word_count=6,
                        mtime=datetime.now(),
                    ),
                    FileInfo(
                        path=tmppath / "large.txt",
                        size_bytes=500,
                        word_count=100,
                        mtime=datetime.now(),
                    ),
                ],
            )

            criteria = ExtractionCriteria(strategy=SelectionStrategy.WORD_COUNT, limit=2)

            extractor = ContentExtractor()
            extracted = extractor.extract_files(root_dir, criteria)

            # Should extract 2 files with highest word counts
            assert len(extracted) == 2
            # Should be sorted by word count descending
            assert extracted[0].path.name == "large.txt"
            assert extracted[1].path.name == "medium.txt"
            # Check that content was loaded
            assert extracted[0].content_preview is not None
            assert extracted[0].token_estimate is not None

    def test_extract_files_by_size(self):
        """Test extracting files with largest sizes."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create files with different sizes
            (tmppath / "small.txt").write_text("small")
            (tmppath / "medium.txt").write_text("x" * 100)
            (tmppath / "large.txt").write_text("x" * 1000)

            # Build directory structure
            root_dir = DirInfo(
                path=tmppath,
                children=[
                    FileInfo(path=tmppath / "small.txt", size_bytes=5, word_count=1),
                    FileInfo(path=tmppath / "medium.txt", size_bytes=100, word_count=1),
                    FileInfo(path=tmppath / "large.txt", size_bytes=1000, word_count=1),
                ],
            )

            criteria = ExtractionCriteria(strategy=SelectionStrategy.FILE_SIZE, limit=2)

            extractor = ContentExtractor()
            extracted = extractor.extract_files(root_dir, criteria)

            # Should extract 2 files with largest sizes
            assert len(extracted) == 2
            # Should be sorted by size descending
            assert extracted[0].path.name == "large.txt"
            assert extracted[1].path.name == "medium.txt"

    def test_extract_with_file_patterns(self):
        """Test extracting files matching specific patterns."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create different file types
            (tmppath / "test.py").write_text("def hello(): pass")
            (tmppath / "test.js").write_text("function hello() {}")
            (tmppath / "test.txt").write_text("hello world")
            (tmppath / "README.md").write_text("# Documentation")

            # Build directory structure
            root_dir = DirInfo(
                path=tmppath,
                children=[
                    FileInfo(path=tmppath / "test.py", size_bytes=19, word_count=3),
                    FileInfo(path=tmppath / "test.js", size_bytes=21, word_count=3),
                    FileInfo(path=tmppath / "test.txt", size_bytes=11, word_count=2),
                    FileInfo(path=tmppath / "README.md", size_bytes=14, word_count=2),
                ],
            )

            criteria = ExtractionCriteria(
                strategy=SelectionStrategy.WORD_COUNT, limit=10, file_patterns=["*.py", "*.js"]
            )

            extractor = ContentExtractor()
            extracted = extractor.extract_files(root_dir, criteria)

            # Should only extract Python and JavaScript files
            assert len(extracted) == 2
            extracted_names = [f.path.name for f in extracted]
            assert "test.py" in extracted_names
            assert "test.js" in extracted_names
            assert "test.txt" not in extracted_names
            assert "README.md" not in extracted_names

    def test_exclude_binary_files(self):
        """Test that binary files are excluded by default."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create text and binary files
            (tmppath / "text.txt").write_text("hello world")
            (tmppath / "binary.bin").write_bytes(b"\x00\x01\x02\x03\xff\xfe")

            # Build directory structure with marked binary file
            root_dir = DirInfo(
                path=tmppath,
                children=[
                    FileInfo(
                        path=tmppath / "text.txt", size_bytes=11, word_count=2, is_binary=False
                    ),
                    FileInfo(
                        path=tmppath / "binary.bin", size_bytes=6, word_count=None, is_binary=True
                    ),
                ],
            )

            criteria = ExtractionCriteria(
                strategy=SelectionStrategy.FILE_SIZE, limit=10, include_binary=False
            )

            extractor = ContentExtractor()
            extracted = extractor.extract_files(root_dir, criteria)

            # Should only extract text files
            assert len(extracted) == 1
            assert extracted[0].path.name == "text.txt"

    def test_include_binary_files(self):
        """Test that binary files are included when requested."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create text and binary files
            (tmppath / "text.txt").write_text("hello world")
            (tmppath / "binary.bin").write_bytes(b"\x00\x01\x02\x03\xff\xfe")

            # Build directory structure with marked binary file
            root_dir = DirInfo(
                path=tmppath,
                children=[
                    FileInfo(
                        path=tmppath / "text.txt", size_bytes=11, word_count=2, is_binary=False
                    ),
                    FileInfo(
                        path=tmppath / "binary.bin", size_bytes=6, word_count=None, is_binary=True
                    ),
                ],
            )

            criteria = ExtractionCriteria(
                strategy=SelectionStrategy.FILE_SIZE, limit=10, include_binary=True
            )

            extractor = ContentExtractor()
            extracted = extractor.extract_files(root_dir, criteria)

            # Should extract both files
            assert len(extracted) == 2
            extracted_names = [f.path.name for f in extracted]
            assert "text.txt" in extracted_names
            assert "binary.bin" in extracted_names

    def test_size_constraints(self):
        """Test file size constraints."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create files with different sizes
            (tmppath / "tiny.txt").write_text("hi")
            (tmppath / "small.txt").write_text("hello world")
            (tmppath / "large.txt").write_text("x" * 1000)

            # Build directory structure
            root_dir = DirInfo(
                path=tmppath,
                children=[
                    FileInfo(path=tmppath / "tiny.txt", size_bytes=2, word_count=1),
                    FileInfo(path=tmppath / "small.txt", size_bytes=11, word_count=2),
                    FileInfo(path=tmppath / "large.txt", size_bytes=1000, word_count=1),
                ],
            )

            criteria = ExtractionCriteria(
                strategy=SelectionStrategy.FILE_SIZE, limit=10, min_size=5, max_size=100
            )

            extractor = ContentExtractor()
            extracted = extractor.extract_files(root_dir, criteria)

            # Should only extract files within size range
            assert len(extracted) == 1
            assert extracted[0].path.name == "small.txt"

    def test_max_content_length(self):
        """Test content preview length limiting."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create a file with long content
            long_content = "word " * 1000  # About 6000 characters
            (tmppath / "long.txt").write_text(long_content)

            # Build directory structure
            root_dir = DirInfo(
                path=tmppath,
                children=[
                    FileInfo(
                        path=tmppath / "long.txt", size_bytes=len(long_content), word_count=2000
                    ),
                ],
            )

            criteria = ExtractionCriteria(strategy=SelectionStrategy.WORD_COUNT, limit=1)

            extractor = ContentExtractor()
            extracted = extractor.extract_files(root_dir, criteria, max_content_length=100)

            # Should extract the file but limit preview length
            assert len(extracted) == 1
            assert len(extracted[0].content_preview) <= 100
            assert extracted[0].content_preview.endswith("word ")

    def test_importance_calculation(self):
        """Test importance score calculation for structure analysis."""
        # This tests the _calculate_importance method indirectly
        # by mocking structure analysis results
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create a Python file with functions and classes
            python_content = """
def function1():
    pass

def function2():
    pass

class MyClass:
    def method1(self):
        pass
"""
            (tmppath / "test.py").write_text(python_content)

            # Build directory structure
            root_dir = DirInfo(
                path=tmppath,
                children=[
                    FileInfo(
                        path=tmppath / "test.py", size_bytes=len(python_content), word_count=10
                    ),
                ],
            )

            criteria = ExtractionCriteria(
                strategy=SelectionStrategy.IMPORTANCE, limit=1, include_structure=True
            )

            extractor = ContentExtractor()
            extracted = extractor.extract_files(root_dir, criteria)

            # Should extract the file and calculate importance score
            assert len(extracted) == 1
            assert extracted[0].importance_score > 0

    def test_nested_directory_structure(self):
        """Test extraction from nested directory structures."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)

            # Create nested structure
            subdir = tmppath / "subdir"
            subdir.mkdir()
            subsub = subdir / "subsub"
            subsub.mkdir()

            # Create files at different levels
            (tmppath / "root.txt").write_text("root content")
            (subdir / "sub.txt").write_text("sub content")
            (subsub / "deep.txt").write_text("deep content with more words")

            # Build nested directory structure
            root_dir = DirInfo(
                path=tmppath,
                children=[
                    FileInfo(path=tmppath / "root.txt", size_bytes=12, word_count=2),
                    DirInfo(
                        path=subdir,
                        children=[
                            FileInfo(path=subdir / "sub.txt", size_bytes=11, word_count=2),
                            DirInfo(
                                path=subsub,
                                children=[
                                    FileInfo(path=subsub / "deep.txt", size_bytes=26, word_count=4),
                                ],
                            ),
                        ],
                    ),
                ],
            )

            criteria = ExtractionCriteria(strategy=SelectionStrategy.WORD_COUNT, limit=2)

            extractor = ContentExtractor()
            extracted = extractor.extract_files(root_dir, criteria)

            # Should find files from all levels
            assert len(extracted) == 2
            extracted_names = [f.path.name for f in extracted]
            assert "deep.txt" in extracted_names  # Most words
            # The other file could be either root.txt or sub.txt depending on word counts
