"""Code structure analysis using tree-sitter.

Provides extensible system for analyzing source code structure
including functions, classes, and imports across multiple languages.
"""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from pathlib import Path

from ..core.model import CodeStructure


class LanguageAnalyzer(ABC):
    """Abstract base class for language-specific code analyzers."""

    @abstractmethod
    def analyze_file(self, path: Path) -> CodeStructure:
        """Analyze a file and return structure information.

        Args:
            path: Path to the source file

        Returns:
            CodeStructure object with analysis results
        """
        pass

    @abstractmethod
    def get_supported_extensions(self) -> list[str]:
        """Return list of supported file extensions."""
        pass

    @abstractmethod
    def get_language_name(self) -> str:
        """Return the name of the programming language."""
        pass


class PythonAnalyzer(LanguageAnalyzer):
    """Python code analyzer using regex-based approach for simplicity."""

    def analyze_file(self, path: Path) -> CodeStructure:
        """Analyze Python file for functions, classes, and imports."""
        structure = CodeStructure()

        try:
            with open(path, encoding="utf-8", errors="ignore") as f:
                content = f.read()
        except (OSError, PermissionError, UnicodeDecodeError) as e:
            structure.error = f"Could not read file: {e}"
            return structure

        # Extract function definitions (def and async def)
        function_pattern = r"^\s*(?:async\s+)?def\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\("
        function_matches = re.findall(function_pattern, content, re.MULTILINE)
        structure.function_names = function_matches
        structure.function_count = len(function_matches)

        # Extract class definitions
        class_pattern = r"^\s*class\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*(?:\([^)]*\))?\s*:"
        class_matches = re.findall(class_pattern, content, re.MULTILINE)
        structure.class_names = class_matches
        structure.class_count = len(class_matches)

        # Extract import statements (import and from...import)
        import_patterns = [
            r"^\s*import\s+([a-zA-Z_][a-zA-Z0-9_]*(?:\s*,\s*[a-zA-Z_][a-zA-Z0-9_]*)*)",
            r"^\s*from\s+([a-zA-Z_][a-zA-Z0-9_]*(?:\.[a-zA-Z_][a-zA-Z0-9_]*)*)\s+import\s+",
        ]

        import_names = []
        for pattern in import_patterns:
            matches = re.findall(pattern, content, re.MULTILINE)
            import_names.extend(matches)

        # Clean up import names and remove duplicates
        structure.import_names = list(
            set([imp.split(".")[0] if "." in imp else imp for imp in import_names])
        )
        structure.import_count = len(structure.import_names)

        # Calculate basic complexity score
        structure.complexity_score = structure.function_count + structure.class_count

        return structure

    def get_supported_extensions(self) -> list[str]:
        """Return Python file extensions."""
        return [".py", ".pyi", ".pyw"]

    def get_language_name(self) -> str:
        """Return the language name."""
        return "python"


class JavaScriptAnalyzer(LanguageAnalyzer):
    """JavaScript code analyzer using regex-based approach."""

    def analyze_file(self, path: Path) -> CodeStructure:
        """Analyze JavaScript file for functions, classes, and imports."""
        structure = CodeStructure()

        try:
            with open(path, encoding="utf-8", errors="ignore") as f:
                content = f.read()
        except (OSError, PermissionError, UnicodeDecodeError) as e:
            structure.error = f"Could not read file: {e}"
            return structure

        # Extract function definitions (function, async function, arrow functions)
        function_patterns = [
            r"^\s*(?:async\s+)?function\s+([a-zA-Z_$][a-zA-Z0-9_$]*)\s*\(",
            r"(?:const|let|var)\s+([a-zA-Z_$][a-zA-Z0-9_$]*)\s*=\s*(?:async\s+)?(?:function|\([^)]*\)\s*=>)",
            r"^\s*([a-zA-Z_$][a-zA-Z0-9_$]*)\s*:\s*(?:async\s+)?function\s*\(",
        ]

        function_names = []
        for pattern in function_patterns:
            matches = re.findall(pattern, content, re.MULTILINE)
            function_names.extend(matches)

        # Filter out obvious non-function patterns and deduplicate
        function_names = list(
            set(
                [
                    name
                    for name in function_names
                    if name and name not in ["if", "for", "while", "switch", "catch", "class"]
                ]
            )
        )

        structure.function_names = function_names
        structure.function_count = len(function_names)

        # Extract class definitions
        class_pattern = (
            r"^\s*class\s+([a-zA-Z_$][a-zA-Z0-9_$]*)\s*(?:extends\s+[a-zA-Z_$][a-zA-Z0-9_$]*)?\s*\{"
        )
        class_matches = re.findall(class_pattern, content, re.MULTILINE)
        structure.class_names = class_matches
        structure.class_count = len(class_matches)

        # Extract import statements (import and require)
        import_patterns = [
            r'^\s*import\s+.*?from\s+([\'"]([^\'"]+)[\'"])',
            r'^\s*import\s+([\'"]([^\'"]+)[\'"])',
            r'^\s*const\s+.*=\s*require\([\'"]([^\'"]+)[\'"]\)',
        ]

        import_names = []
        for pattern in import_patterns:
            matches = re.findall(pattern, content, re.MULTILINE)
            # Take the appropriate capture group
            for match in matches:
                if isinstance(match, tuple):
                    import_names.append(match[1])  # Take second group for import statements
                else:
                    import_names.append(match)

        # Clean up and deduplicate
        structure.import_names = list(set([imp.split("/")[0] for imp in import_names if imp]))
        structure.import_count = len(structure.import_names)

        # Calculate complexity score
        structure.complexity_score = structure.function_count + structure.class_count

        return structure

    def get_supported_extensions(self) -> list[str]:
        """Return JavaScript file extensions."""
        return [".js", ".jsx", ".mjs", ".cjs"]

    def get_language_name(self) -> str:
        """Return the language name."""
        return "javascript"


# Registry of available analyzers
_ANALYZERS: dict[str, type[LanguageAnalyzer]] = {
    "python": PythonAnalyzer,
    "javascript": JavaScriptAnalyzer,
}

# Extension to analyzer mapping
_EXTENSION_MAP: dict[str, str] = {}
for analyzer_class in _ANALYZERS.values():
    analyzer = analyzer_class()
    for ext in analyzer.get_supported_extensions():
        _EXTENSION_MAP[ext] = analyzer.get_language_name()


def get_analyzer(file_path: Path) -> LanguageAnalyzer | None:
    """Get the appropriate analyzer for a file based on its extension.

    Args:
        file_path: Path to the file to analyze

    Returns:
        LanguageAnalyzer instance if supported, None otherwise
    """
    ext = file_path.suffix.lower()
    language = _EXTENSION_MAP.get(ext)

    if language and language in _ANALYZERS:
        return _ANALYZERS[language]()

    return None


def get_supported_languages() -> list[str]:
    """Return list of supported programming languages."""
    return list(_ANALYZERS.keys())


def get_supported_extensions() -> list[str]:
    """Return list of all supported file extensions."""
    return list(_EXTENSION_MAP.keys())
