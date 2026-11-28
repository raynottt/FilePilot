# Changelog

Notable user-facing changes are recorded here. Dates are added when a release is published.

## 0.1.0 — Initial public source release

### Added

- FilePilot product identity and public source documentation.
- MIT license, project metadata and separated runtime/build/development dependencies.
- GitHub Actions CI for syntax compilation and core unit tests.
- Durable transaction manifests for rename and Undo operations.
- Atomic backup publication: snapshots are built in an incomplete staging directory and become visible as complete backups only after file/hash verification.
- Startup reconciliation for completed operations and rollback of interrupted rename transactions.
- Regression tests for interrupted staging, interrupted finalization and completed-operation history recovery.
- Rust migration plan in `ROADMAP.md`.

### Preserved

- Existing Python/PySide6 application and file-operation behaviour.
- Legacy Manga Renamer settings identifiers and backup folder naming for compatibility with existing user data.
