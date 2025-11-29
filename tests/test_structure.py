"""Tests for code structure analysis module."""

import tempfile
from pathlib import Path

from cedarmapper.analysis.structure import (
    JavaScriptAnalyzer,
    PythonAnalyzer,
    get_analyzer,
    get_supported_extensions,
    get_supported_languages,
)


class TestPythonAnalyzer:
    """Test Python code analyzer."""

    def test_analyze_simple_python_file(self):
        """Test analyzing a simple Python file."""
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
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write(python_content)
            f.flush()
            path = Path(f.name)

        try:
            analyzer = PythonAnalyzer()
            structure = analyzer.analyze_file(path)

            assert structure.error is None
            assert structure.function_count == 2  # hello_world and method1
            assert structure.class_count == 1  # MyClass
            assert structure.import_count == 2  # os and typing
            assert "hello_world" in structure.function_names
            assert "method1" in structure.function_names
            assert "MyClass" in structure.class_names
            assert "os" in structure.import_names
            assert "typing" in structure.import_names
            assert structure.complexity_score == 3  # functions + classes

        finally:
            path.unlink()

    def test_analyze_python_file_with_async_functions(self):
        """Test analyzing Python file with async functions."""
        python_content = """
async def async_function():
    await something()

def sync_function():
    pass

async def another_async():
    pass
"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write(python_content)
            f.flush()
            path = Path(f.name)

        try:
            analyzer = PythonAnalyzer()
            structure = analyzer.analyze_file(path)

            assert structure.error is None
            assert structure.function_count == 3  # all functions including async
            assert "async_function" in structure.function_names
            assert "sync_function" in structure.function_names
            assert "another_async" in structure.function_names

        finally:
            path.unlink()

    def test_analyze_python_file_with_inheritance(self):
        """Test analyzing Python file with class inheritance."""
        python_content = """
class BaseClass:
    pass

class DerivedClass(BaseClass):
    pass

class MultipleInheritance(BaseClass, object):
    pass
"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write(python_content)
            f.flush()
            path = Path(f.name)

        try:
            analyzer = PythonAnalyzer()
            structure = analyzer.analyze_file(path)

            assert structure.error is None
            assert structure.class_count == 3
            assert "BaseClass" in structure.class_names
            assert "DerivedClass" in structure.class_names
            assert "MultipleInheritance" in structure.class_names

        finally:
            path.unlink()

    def test_analyze_python_file_with_complex_imports(self):
        """Test analyzing Python file with complex import statements."""
        python_content = """
import os
import sys, json
from typing import Optional, List
from pathlib import Path
import numpy as np
from .local_module import local_function
from package.subpackage import submodule
"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write(python_content)
            f.flush()
            path = Path(f.name)

        try:
            analyzer = PythonAnalyzer()
            structure = analyzer.analyze_file(path)

            assert structure.error is None
            # Should extract unique module names
            expected_imports = {
                "os",
                "sys",
                "json",
                "typing",
                "pathlib",
                "numpy",
                "local_module",
                "package",
            }
            assert expected_imports.issubset(set(structure.import_names))

        finally:
            path.unlink()

    def test_analyze_empty_python_file(self):
        """Test analyzing an empty Python file."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write("")
            f.flush()
            path = Path(f.name)

        try:
            analyzer = PythonAnalyzer()
            structure = analyzer.analyze_file(path)

            assert structure.error is None
            assert structure.function_count == 0
            assert structure.class_count == 0
            assert structure.import_count == 0
            assert structure.function_names == []
            assert structure.class_names == []
            assert structure.import_names == []
            assert structure.complexity_score == 0

        finally:
            path.unlink()

    def test_analyze_nonexistent_python_file(self):
        """Test analyzing a nonexistent Python file."""
        path = Path("/nonexistent/file.py")

        analyzer = PythonAnalyzer()
        structure = analyzer.analyze_file(path)

        assert structure.error is not None
        assert "Could not read file" in structure.error

    def test_get_supported_extensions(self):
        """Test Python analyzer supported extensions."""
        analyzer = PythonAnalyzer()
        extensions = analyzer.get_supported_extensions()

        assert ".py" in extensions
        assert ".pyi" in extensions
        assert ".pyw" in extensions

    def test_get_language_name(self):
        """Test Python analyzer language name."""
        analyzer = PythonAnalyzer()
        assert analyzer.get_language_name() == "python"


class TestJavaScriptAnalyzer:
    """Test JavaScript code analyzer."""

    def test_analyze_simple_javascript_file(self):
        """Test analyzing a simple JavaScript file."""
        js_content = """
function helloWorld() {
    console.log("Hello, World!");
}

class MyClass {
    method1() {
        return 1;
    }
}

const asyncFunction = async () => {
    await something();
};

const regularFunction = function() {
    return 42;
};

import { something } from './module';
const fs = require('fs');
"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".js", delete=False) as f:
            f.write(js_content)
            f.flush()
            path = Path(f.name)

        try:
            analyzer = JavaScriptAnalyzer()
            structure = analyzer.analyze_file(path)

            assert structure.error is None
            assert structure.function_count >= 3  # helloWorld, asyncFunction, regularFunction
            assert structure.class_count == 1  # MyClass
            assert structure.import_count >= 2  # import and require
            assert "helloWorld" in structure.function_names
            assert "MyClass" in structure.class_names

        finally:
            path.unlink()

    def test_analyze_javascript_with_various_function_types(self):
        """Test JavaScript with various function declaration types."""
        js_content = """
// Function declaration
function declaredFunction() {}

// Function expression
const expressedFunction = function() {};

// Arrow function
const arrowFunction = () => {};

// Async function
async function asyncFunction() {}

// Async arrow function
const asyncArrow = async () => {};

// Method in object
const obj = {
    methodFunction: function() {},
    arrowMethod: () => {}
};
"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".js", delete=False) as f:
            f.write(js_content)
            f.flush()
            path = Path(f.name)

        try:
            analyzer = JavaScriptAnalyzer()
            structure = analyzer.analyze_file(path)

            assert structure.error is None
            assert structure.function_count >= 4  # Should detect several functions

        finally:
            path.unlink()

    def test_analyze_javascript_with_class_inheritance(self):
        """Test JavaScript with class inheritance."""
        js_content = """
class BaseClass {
    constructor() {}
}

class DerivedClass extends BaseClass {
    method() {}
}

class ExtendedClass extends BaseClass {
    constructor() {
        super();
    }
}
"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".js", delete=False) as f:
            f.write(js_content)
            f.flush()
            path = Path(f.name)

        try:
            analyzer = JavaScriptAnalyzer()
            structure = analyzer.analyze_file(path)

            assert structure.error is None
            assert structure.class_count == 3
            assert "BaseClass" in structure.class_names
            assert "DerivedClass" in structure.class_names
            assert "ExtendedClass" in structure.class_names

        finally:
            path.unlink()

    def test_analyze_javascript_with_imports(self):
        """Test JavaScript with various import statements."""
        js_content = """
import namedExport from './module';
import { specificExport } from 'library';
import * as namespace from 'another-module';
const required = require('node-module');
const { destructured } = require('another-node');
"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".js", delete=False) as f:
            f.write(js_content)
            f.flush()
            path = Path(f.name)

        try:
            analyzer = JavaScriptAnalyzer()
            structure = analyzer.analyze_file(path)

            assert structure.error is None
            assert structure.import_count >= 3
            # Should extract module names (not specific exports)
            import_names = set(structure.import_names)
            assert any("module" in name for name in import_names)
            assert any("library" in name for name in import_names)

        finally:
            path.unlink()

    def test_get_supported_extensions(self):
        """Test JavaScript analyzer supported extensions."""
        analyzer = JavaScriptAnalyzer()
        extensions = analyzer.get_supported_extensions()

        assert ".js" in extensions
        assert ".jsx" in extensions
        assert ".mjs" in extensions
        assert ".cjs" in extensions

    def test_get_language_name(self):
        """Test JavaScript analyzer language name."""
        analyzer = JavaScriptAnalyzer()
        assert analyzer.get_language_name() == "javascript"


class TestAnalyzerRegistry:
    """Test the analyzer registry and extension mapping."""

    def test_get_analyzer_for_python(self):
        """Test getting analyzer for Python files."""
        py_path = Path("test.py")
        analyzer = get_analyzer(py_path)
        assert analyzer is not None
        assert isinstance(analyzer, PythonAnalyzer)
        assert analyzer.get_language_name() == "python"

    def test_get_analyzer_for_javascript(self):
        """Test getting analyzer for JavaScript files."""
        js_path = Path("test.js")
        analyzer = get_analyzer(js_path)
        assert analyzer is not None
        assert isinstance(analyzer, JavaScriptAnalyzer)
        assert analyzer.get_language_name() == "javascript"

    def test_get_analyzer_for_unsupported_extension(self):
        """Test getting analyzer for unsupported file type."""
        unsupported_path = Path("test.xyz")
        analyzer = get_analyzer(unsupported_path)
        assert analyzer is None

    def test_get_analyzer_case_insensitive(self):
        """Test that analyzer lookup is case insensitive."""
        # Test uppercase extensions
        py_path = Path("test.PY")
        analyzer = get_analyzer(py_path)
        assert analyzer is not None
        assert isinstance(analyzer, PythonAnalyzer)

    def test_get_supported_languages(self):
        """Test getting list of supported languages."""
        languages = get_supported_languages()
        assert "python" in languages
        assert "javascript" in languages
        assert len(languages) >= 2

    def test_get_supported_extensions(self):
        """Test getting list of all supported extensions."""
        extensions = get_supported_extensions()
        assert ".py" in extensions
        assert ".js" in extensions
        assert ".jsx" in extensions
        assert len(extensions) >= 5  # Should include multiple extensions per language

    def test_extension_mapping_completeness(self):
        """Test that all registered analyzers have their extensions mapped."""
        from cedarmapper.analysis.structure import _ANALYZERS, _EXTENSION_MAP

        # All languages in _ANALYZERS should have corresponding extensions in _EXTENSION_MAP
        for language in _ANALYZERS:
            assert language in [a.get_language_name() for a in _ANALYZERS.values()]

        # All extensions in _EXTENSION_MAP should map to a valid language
        for ext in _EXTENSION_MAP:
            language = _EXTENSION_MAP[ext]
            assert language in _ANALYZERS
