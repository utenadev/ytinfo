# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- `task mypy` command for type checking
- `task lint` as alias for mypy
- CHANGELOG.md
- CONTRIBUTING.md

## [0.1.0] - 2025-01-19

### Added
- Initial release of ytinfo CLI tool
- **scan** command: Scan YouTube channels for videos matching regex patterns
- **diff** command: Show new videos not in storage
- **list** command: List stored videos with multiple output formats
- Full-width number support (e.g., `第１話` → episode 1)
- Channel-based caching with 1-hour TTL
- Atomic file writes for state file safety
- File corruption handling with automatic backups
- pytest test suite with 24 tests
- Type hints with mypy support
- Package configuration with pyproject.toml

### Changed
- Migrated from standard `re` to `regex` package for advanced Unicode support
- Refactored storage to use dataclasses (State, Channel, Series, Video)
- Updated data access from dict-style to attribute access

### Fixed
- Data loss bug when using `--limit` parameter (ID-based merge)
- Race condition in file locking (atomic write pattern)
- Concurrent write protection with portalocker

### Developer Tools
- go-task integration for development workflows
- Pre-commit hooks support (format + lint)
- GitHub Actions CI configuration

## [0.0.1] - 2025-12-XX

### Added
- Proof of concept implementation
- Basic YouTube channel scanning
- Episode number extraction for Japanese content
