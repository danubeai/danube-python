# Changelog

All notable changes to the Danube Python SDK will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-02-01

### Added
- Initial release of Danube Python SDK
- **Synchronous and asynchronous client support**
  - `DanubeClient` for sync usage
  - `AsyncDanubeClient` for async/await
- **Services Resource**
  - List and search services
  - Get service details
  - Get tools for a service
- **Tools Resource**
  - Semantic search for tools
  - Execute tools by ID or name
  - Full parameter validation
- **Skills Resource**
  - Search skills marketplace
  - Get skill content (SKILL.md, scripts, references)
- **Identity Resource**
  - Get user profile and identity
  - Search user contacts
- **Comprehensive error handling**
  - Typed exceptions for different error cases
  - Rate limit detection and retry-after support
  - Configuration required error handling
- **Type hints and Pydantic models**
  - Full type safety with mypy
  - Validated request/response models
- **Production-ready features**
  - Automatic retries with exponential backoff
  - Configurable timeouts
  - Connection pooling
  - Context manager support
- **Full documentation and examples**
  - README with usage examples
  - API reference
  - Error handling guide
