# FilePilot Roadmap

This is a direction, not a promise of dates. Python remains the reference implementation until a Rust replacement proves behavioural parity.

## 0.1.x — Reliability
- [x] Public source structure, MIT license and AI-assisted development disclosure.
- [x] Durable transaction manifest and startup recovery for interrupted rename operations.
- [ ] Validate Windows 10/11 packaging on clean machines.
- [ ] Add Qt worker/startup recovery integration tests.
- [ ] Add Windows tests for Unicode names, long paths, locked files, permissions and large batches.
- [ ] Improve backup inspection, retention and guided recovery.
- [ ] Expand rename selectors beyond numeric filename stems.

## Rust migration — gradual, core first

### 1. Specify the engine contract
- Freeze behaviour for scanning, natural sorting, planning, conflict detection, backups, Undo, recovery and CBZ.
- Create shared golden fixtures for Python and Rust.
- Define versioned request/result structures and structured errors.
- Benchmark realistic directories before choosing what to port.

### 2. Build a standalone Rust core
- Create `rust/filepilot-core/`.
- Port pure logic first: natural sorting, numeric token parsing, plan generation and filename validation.
- Add property-based tests for deterministic plans, uniqueness and conflict rejection.
- Keep filesystem mutation behind a narrow transaction API.

### 3. Integrate Rust with Python
- Expose the crate with PyO3 and build wheels with maturin.
- Keep a Python fallback during migration.
- Run parity tests against the same fixture corpus.
- Validate Windows wheels across supported Python versions and architectures.

### 4. Port safety-critical operations
- Transaction staging/finalization and crash recovery.
- SHA-256 backup manifests and safe restore.
- Undo history reconciliation.
- CBZ creation and CRC verification.
- Run destructive tests only against disposable directories.

### 5. Make Rust the default
- Require parity and clean Windows release builds.
- Switch the default backend only after test and benchmark evidence supports it.
- Keep Python fallback for at least one transition release.
- Remove duplicated Python core only after migration notes and fallback period are complete.

## Longer term
- General file selectors, reusable profiles and exportable plans.
- Batch move/organize actions with preview, backup and rollback.
- Duplicate detection using hashes and explicit confirmation.
- Additional archive formats, localization and accessibility improvements.

## Non-goals for the first release
- Cloud processing or uploading user files.
- Silent background changes without confirmation.
- Rewriting the entire UI in Rust before the core contract is stable.
