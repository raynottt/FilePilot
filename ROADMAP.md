# FilePilot Roadmap

This roadmap describes direction, not promises or release dates. Items may change as the project gains users and test coverage. The Python core remains the source of truth until a replacement proves behavioural parity.

## Current baseline — 0.1.0

- [x] Publish a clean source repository with an MIT license.
- [x] Document the current scope and limitations.
- [x] Separate runtime, development and build dependencies.
- [x] Add CI for core tests and supported Python versions.
- [x] Persist an operation manifest before bulk rename/Undo operations.
- [x] Recover interrupted rename transactions on the next launch.
- [ ] Validate the packaged application on clean Windows 10/11 machines.

## Near-term: reliability and usability

- [ ] Add integration tests for the Qt worker lifecycle and startup recovery UI.
- [ ] Add a Windows CI job that builds the PyInstaller executable and uploads it as a workflow artifact.
- [ ] Add test coverage for long paths, Unicode filenames, locked files, permission errors and large batches on Windows.
- [ ] Add a backup retention/inspection screen with disk-space estimates and explicit cleanup controls.
- [ ] Improve restore-from-backup UX and provide a guided recovery view when automatic recovery cannot safely proceed.
- [ ] Expand rename rules beyond numeric filename stems: literal/pattern matching, prefix/suffix operations and extension-aware filters.
- [ ] Add dry-run/exportable plans and reusable rename profiles.
- [ ] Add optional batch move/organize actions only after their conflict and rollback semantics are specified and tested.

## Architecture: prepare the Rust boundary

Before writing Rust, stabilise the engine contract while the Python implementation is still authoritative:

1. Extract a documented, UI-independent core API: scan, plan, validate, execute, recover, backup, restore and archive.
2. Define versioned request/result structures with explicit path, conflict, warning and progress fields.
3. Add golden fixtures for representative filenames, version suffixes, collisions, swaps, Unicode and rollback scenarios.
4. Benchmark realistic workloads (thousands and tens of thousands of files) to identify whether Rust provides a meaningful benefit.
5. Keep filesystem mutation behind a narrow transaction interface. The UI must never implement rename or rollback logic itself.

## Rust migration plan

The intended first Rust milestone is a **Rust core with the existing PySide6 UI retained**, not an immediate rewrite of the whole desktop application.

### Phase 1 — specification and parity fixtures

- [ ] Freeze documented behaviour for current rename modes, natural sorting, conflict detection, backup manifests, Undo and CBZ creation.
- [ ] Build fixture-driven tests that can run against both Python and Rust implementations.
- [ ] Define a versioned, language-neutral data contract (initially JSON-compatible structs).
- [ ] Capture baseline timings and memory use for representative collections.

### Phase 2 — standalone Rust crate

- [ ] Create `rust/filepilot-core/` as a Rust library crate.
- [ ] Implement pure logic first: natural sort keys, numeric token parsing, rename planning and filename validation.
- [ ] Add property-based tests for uniqueness, deterministic plans and invalid target rejection.
- [ ] Implement filesystem operations only after pure planning reaches parity with Python.
- [ ] Use explicit error types and structured operation events rather than UI-specific strings.

### Phase 3 — Python integration

- [ ] Expose the Rust core through PyO3 and build wheels with maturin.
- [ ] Keep Python fallback mode available during the migration.
- [ ] Add parity tests that compare Python and Rust plans and results on the same fixture corpus.
- [ ] Build and test Windows wheels for every supported Python version/architecture before enabling the Rust backend by default.

### Phase 4 — migrate safety-critical operations

- [ ] Port transaction staging/finalization and crash recovery.
- [ ] Port backup manifests, SHA-256 verification and safe restore.
- [ ] Port Undo history reconciliation.
- [ ] Port CBZ creation and CRC validation.
- [ ] Run destructive-operation tests against disposable directories on Windows and Linux.

### Phase 5 — make Rust the default core

- [ ] Require full parity for supported operations and a clean Windows release build.
- [ ] Make Rust the default backend only after test and benchmark evidence supports the change.
- [ ] Keep the Python fallback for at least one transition release.
- [ ] Remove duplicated Python core logic only after the fallback period and migration notes are complete.

## Longer-term ideas

- [ ] More general file selectors and reusable batch-operation pipelines.
- [ ] Organize files into folders using previewable rules.
- [ ] Duplicate detection using hashes, with explicit user confirmation before any destructive action.
- [ ] Additional archive formats and archive inspection.
- [ ] Optional plug-in interface for future operations.
- [ ] Localization and accessibility improvements.

## Non-goals for the first public release

- Cloud processing or uploading user files.
- An automatic background organiser that changes files without confirmation.
- Rewriting the UI in Rust before the core contract and parity suite are stable.
