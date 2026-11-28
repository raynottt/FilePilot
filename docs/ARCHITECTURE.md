# Architecture

FilePilot is currently a small Windows desktop application with a deliberate boundary between its UI and filesystem logic.

## Current modules

- `main.py` owns the PySide6 window, widgets, Qt worker threads and presentation of results.
- `renamer_core.py` owns scanning, natural sorting, rename planning, validation, transactional filesystem changes, backup verification, Undo history and CBZ generation.
- `test_core.py` exercises the core using temporary directories; tests do not touch a user's real collection.

The repository keeps this compact structure for the first public source release. The next structural refactor should be behaviour-preserving and test-led. The planned direction is documented in [ROADMAP.md](../ROADMAP.md).

## Rename lifecycle

1. `scan_files()` reads the selected directory and returns immutable file entries. Recursive traversal is opt-in; directories and symlinks are not renamed.
2. `build_plan()` calculates destination names and annotates invalid names and conflicts without modifying files.
3. The UI presents the plan and asks for confirmation.
4. The worker creates and verifies a backup snapshot when the backup option is enabled.
5. `JournalStore.execute_rename()` asks `execute_rename_pairs()` to write a durable transaction manifest before the first rename.
6. Files are moved to unique temporary names, then moved to their final names. If a normal filesystem error occurs, the core attempts a rollback.
7. The completed operation is persisted in Undo history before the worker reports success to the UI.

## Crash recovery

The pending transaction manifest is stored beside the application's local Undo history, not in the user's selected collection. It records source, target and temporary paths, transaction phase and operation metadata.

At startup, `JournalStore.recover_pending_transaction()`:

- reconciles a completed rename into Undo history if the process stopped after filesystem finalization but before history was saved;
- reconciles a completed Undo operation with the history file;
- rolls back an operation interrupted during staging/finalization;
- leaves the manifest in place and reports a recovery warning if it cannot prove that recovery is safe.

Recovery is intentionally conservative: it does not overwrite an unexpected file at an original path. If the recovery process cannot safely proceed, preserve the manifest and temporary files for inspection.

## Persistent compatibility

The initial project was distributed under the name Manga Renamer. The current app keeps the historical Qt settings/application identifiers and the `.manga_renamer_backups` folder name so an existing installation can retain settings, Undo history and backup snapshots. The visible product name is FilePilot. A future migration of persistent paths must be explicit and tested.

## Rust boundary

The planned Rust crate should replace only the UI-independent core initially. PySide6 remains responsible for presentation and interaction. Both implementations must use the same versioned request/result contract and fixture corpus until parity is demonstrated.
