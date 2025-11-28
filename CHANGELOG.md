# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Planned
- Additional output formats (JSON, CSV)
- Plugin system for custom analyzers
- Integration with popular IDEs
- Web-based repository visualization

## [0.1.0] - 2025-11-28

### Added
- **Initial release** of CedarMapper CLI tool
- **Directory traversal** with configurable depth limits
- **Word counting** for text files using system `wc` tool
- **Binary file detection** using `file` command with Python fallback
- **Multiple output formats**:
  - Flat list view with sortable columns
  - Tree view with indentation and prefixes
  - Tree-only mode for path listing
  - Structured YAML output for LLM consumption

- **Advanced sorting system** with 13 sort keys:
  - Word count (`w`), Size (`s`), Date (`d`), Depth (`i`)
  - Name (`n`), Path (`p`), File count (`f`), Directory count (`r`)
  - Average words (`a`), Average size (`z`), Binary flag (`b`)
  - Multi-key sorting with reverse flags (e.g., `"i-sd"`)

- **Analytics columns** for comprehensive repository analysis:
  - Node depth tracking
  - File and directory counts per directory
  - Average words per file (directories)
  - Average size per file (directories)
  - Conditional computation for performance optimization

- **Performance optimizations**:
  - Linux tool integration (`file`, `wc`, `stat`)
  - Conditional feature computation based on displayed columns
  - Efficient aggregation during directory traversal
  - Safe fallbacks for non-Linux environments

- **User experience features**:
  - Git-style line limiting (`-N` syntax)
  - Multiple date formats (ISO seconds, day-only)
  - Numbered indentation for tree views
  - Comprehensive CLI help and examples
  - 55 comprehensive tests with coverage reporting

- **Developer-focused features**:
  - LLM-optimized YAML output with front matter
  - Structured data for programmatic consumption
  - Extensible architecture for future enhancements
  - Type hints throughout the codebase
  - Comprehensive documentation

### Configuration
- **PyPI package**: `cedarmapper` with entry point `cedarmapper ls`
- **Python support**: 3.12+ with modern type annotations
- **Dependencies**: Click (CLI framework), PyYAML (output format)
- **Development tools**: Black, Ruff, MyPy, pytest
- **License**: Apache 2.0

### Documentation
- Comprehensive README with 50+ usage examples
- API documentation for all modules
- Development setup instructions
- Contributing guidelines
- Security policy and code of conduct

## [Future Roadmap]

### Version 0.2.0 (Planned)
- **Output formats**: JSON, CSV, Markdown table
- **Filtering system**: File type filters, size filters, date ranges
- **Integration**: GitHub Actions, CI/CD pipeline tools
- **Performance**: Parallel processing for large repositories

### Version 0.3.0 (Planned)
- **Web interface**: Interactive repository visualization
- **Comparison mode**: Before/after repository analysis
- **Plugin system**: Custom analyzers and formatters
- **Database export**: SQLite integration for historical data

### Version 1.0.0 (Target)
- **Stable API**: Public API for third-party integration
- **Advanced features**: Machine learning integration for code analysis
- **Enterprise features**: Team collaboration, reporting dashboards
- **Ecosystem**: Integration with popular development tools

---

## Version Summary

- **0.1.0**: Foundation release with core repository analysis capabilities
- **0.2.0**: Enhanced output and filtering capabilities
- **0.3.0**: Interactive features and extensibility
- **1.0.0**: Production-ready with enterprise features

## Migration Notes

### From 0.1.x to 0.2.x (Future)
- No breaking changes expected
- New output formats will be additive
- Existing CLI options remain stable
- Performance improvements will be transparent

### Compatibility Guarantees

- **CLI interface**: Stable until 1.0.0
- **YAML output format**: Semantic versioning for schema changes
- **Python API**: Internal APIs may change until 1.0.0
- **Configuration files**: Backward compatible where possible

---

*For detailed release notes and upgrade instructions, see the [GitHub Releases](https://github.com/yourusername/cedarmapper/releases) page.*