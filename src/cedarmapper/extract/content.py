"""Content extraction functionality for CedarMapper.

Provides intelligent file selection and content extraction capabilities
with support for various selection criteria and output formats.
"""

from __future__ import annotations

import math
from enum import Enum

from ..analysis.structure import get_analyzer
from ..core.model import DirInfo, FileInfo


class SelectionStrategy(Enum):
    """Strategies for selecting files for content extraction."""

    WORD_COUNT = "word_count"  # Files with highest word counts
    FILE_SIZE = "file_size"  # Files with largest sizes
    RECENT_CHANGES = "recent_changes"  # Most recently modified files
    FUNCTION_COUNT = "function_count"  # Files with most functions
    CLASS_COUNT = "class_count"  # Files with most classes
    IMPORTANCE = "importance"  # Files with highest importance scores
    FILE_PATTERN = "file_pattern"  # Files matching specific patterns


class ExtractionCriteria:
    """Criteria for content extraction."""

    def __init__(
        self,
        strategy: SelectionStrategy = SelectionStrategy.WORD_COUNT,
        limit: int = 10,
        file_patterns: list[str] | None = None,
        include_binary: bool = False,
        min_size: int | None = None,
        max_size: int | None = None,
        since_date: str | None = None,
        include_structure: bool = False,
    ):
        """Initialize extraction criteria.

        Args:
            strategy: Selection strategy for determining which files to extract
            limit: Maximum number of files to extract
            file_patterns: List of file patterns to include (e.g., ["*.py", "*.js"])
            include_binary: Whether to include binary files
            min_size: Minimum file size in bytes
            max_size: Maximum file size in bytes
            since_date: Only include files modified since this date
            include_structure: Whether to include code structure analysis
        """
        self.strategy = strategy
        self.limit = limit
        self.file_patterns = file_patterns or []
        self.include_binary = include_binary
        self.min_size = min_size
        self.max_size = max_size
        self.since_date = since_date
        self.include_structure = include_structure


class ContentExtractor:
    """Handles content extraction from repository files."""

    def __init__(self):
        """Initialize the content extractor."""
        pass

    def extract_files(
        self,
        root_dir: DirInfo,
        criteria: ExtractionCriteria,
        max_content_length: int = 10000,
    ) -> list[FileInfo]:
        """Extract files based on specified criteria.

        Args:
            root_dir: Root directory information
            criteria: Extraction criteria
            max_content_length: Maximum content length per file

        Returns:
            List of selected FileInfo objects with loaded content
        """
        # Collect all files that match basic criteria
        candidates = self._collect_candidates(root_dir, criteria)

        # Sort candidates according to strategy
        sorted_candidates = self._sort_candidates(candidates, criteria)

        # Apply limit and load content
        selected = []
        for file_info in sorted_candidates[: criteria.limit]:
            if self._load_file_content(file_info, criteria, max_content_length):
                selected.append(file_info)

        return selected

    def _collect_candidates(
        self,
        root_dir: DirInfo,
        criteria: ExtractionCriteria,
    ) -> list[FileInfo]:
        """Collect candidate files that match basic criteria.

        Args:
            root_dir: Root directory information
            criteria: Extraction criteria

        Returns:
            List of FileInfo objects matching criteria
        """
        candidates = []

        def collect_from_node(node):
            if isinstance(node, FileInfo):
                # Apply basic filters
                if not self._matches_criteria(node, criteria):
                    return

                # Perform code structure analysis if requested
                if criteria.include_structure:
                    analyzer = get_analyzer(node.path)
                    if analyzer:
                        structure = analyzer.analyze_file(node.path)
                        node.function_count = structure.function_count
                        node.class_count = structure.class_count
                        node.import_count = structure.import_count
                        # Calculate importance score based on structure
                        node.importance_score = self._calculate_importance(node, structure)

                candidates.append(node)
            elif isinstance(node, DirInfo):
                for child in node.children:
                    collect_from_node(child)

        collect_from_node(root_dir)
        return candidates

    def _matches_criteria(self, file_info: FileInfo, criteria: ExtractionCriteria) -> bool:
        """Check if a file matches the extraction criteria.

        Args:
            file_info: File information
            criteria: Extraction criteria

        Returns:
            True if file matches criteria, False otherwise
        """
        # Skip binary files unless explicitly included
        if file_info.is_binary and not criteria.include_binary:
            return False

        # Check file size constraints
        if criteria.min_size and file_info.size_bytes < criteria.min_size:
            return False
        if criteria.max_size and file_info.size_bytes > criteria.max_size:
            return False

        # Check file patterns
        if criteria.file_patterns:
            import fnmatch

            file_name = file_info.path.name
            if not any(fnmatch.fnmatch(file_name, pattern) for pattern in criteria.file_patterns):
                return False

        # TODO: Implement date filtering when criteria.since_date is provided
        # This would require date parsing and comparison

        return True

    def _sort_candidates(
        self,
        candidates: list[FileInfo],
        criteria: ExtractionCriteria,
    ) -> list[FileInfo]:
        """Sort candidates according to the selection strategy.

        Args:
            candidates: List of FileInfo objects
            criteria: Extraction criteria

        Returns:
            Sorted list of FileInfo objects
        """
        if criteria.strategy == SelectionStrategy.WORD_COUNT:
            sort_key = lambda f: (f.word_count or 0, f.size_bytes)
        elif criteria.strategy == SelectionStrategy.FILE_SIZE:
            sort_key = lambda f: f.size_bytes
        elif criteria.strategy == SelectionStrategy.RECENT_CHANGES:
            sort_key = lambda f: f.mtime
        elif criteria.strategy == SelectionStrategy.FUNCTION_COUNT:
            sort_key = lambda f: f.function_count
        elif criteria.strategy == SelectionStrategy.CLASS_COUNT:
            sort_key = lambda f: f.class_count
        elif criteria.strategy == SelectionStrategy.IMPORTANCE:
            sort_key = lambda f: f.importance_score
        else:
            sort_key = lambda f: f.path.name  # Fallback to alphabetical

        # Sort in descending order (highest values first)
        return sorted(candidates, key=sort_key, reverse=True)

    def _load_file_content(
        self,
        file_info: FileInfo,
        criteria: ExtractionCriteria,
        max_length: int,
    ) -> bool:
        """Load content for a file.

        Args:
            file_info: File information to load content for
            criteria: Extraction criteria
            max_length: Maximum content length

        Returns:
            True if content was loaded successfully, False otherwise
        """
        try:
            with open(file_info.path, encoding="utf-8", errors="ignore") as f:
                content = f.read()

            # Store full content if requested
            if criteria.include_structure:
                file_info.content = content

            # Store preview (first N characters)
            file_info.content_preview = content[:max_length]

            # Estimate token count (rough approximation: 1 token ≈ 4 characters)
            file_info.token_estimate = math.ceil(len(content) / 4)

            return True

        except (OSError, PermissionError, UnicodeDecodeError):
            return False

    def _calculate_importance(self, file_info: FileInfo, structure) -> float:
        """Calculate importance score for a file based on structure analysis.

        Args:
            file_info: File information
            structure: Code structure analysis results

        Returns:
            Importance score (higher = more important)
        """
        # Base score from structure complexity
        score = structure.complexity_score

        # Bonus for larger word counts (content density)
        if file_info.word_count:
            score += math.log(file_info.word_count + 1) * 0.1

        # Bonus for documentation files
        if any(doc in file_info.path.name.lower() for doc in ["readme", "doc", "license"]):
            score += 2.0

        # Bonus for main/entry point files
        if file_info.path.name in ["main.py", "index.js", "app.py", "__init__.py"]:
            score += 1.5

        # Normalize score (avoid extremely high values)
        return min(score, 100.0)
