<div align="center">

# FilePilot

### Move. Rename. Organize.

**A safety-first desktop toolkit for working with large batches of files.**

[![CI](https://github.com/raynottt/FilePilot/actions/workflows/ci.yml/badge.svg)](https://github.com/raynottt/FilePilot/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-6f5bd3.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/Platform-Windows-0078D4.svg)](#requirements)

</div>

---

FilePilot helps turn chaotic folders and numbered file collections into predictable, organized sets. Preview changes before applying them, keep verified backups, undo the latest operation, and build validated CBZ archives — all locally on your machine.

> **Project status:** early public source release (`0.1.0`). The Python implementation is the current reference implementation. See the [roadmap](ROADMAP.md) for planned work, including a gradual Rust core migration.

## What it does today

| Tool | Current behaviour |
| --- | --- |
| **Bulk renaming** | Scans regular files whose filename stem contains at least one digit; supports padding, offsets, sequential numbering, custom templates and version suffix handling. |
| **Preview and validation** | Builds a rename plan before changing anything; reports invalid names, duplicate targets and conflicts with files that are not moving. |
| **Transactional rename** | Uses a two-phase temporary-name strategy, avoids intentional overwrites and attempts a full rollback if a filesystem operation fails. |
| **Crash recovery** | Persists an operation manifest before renaming. On the next launch, FilePilot can roll back an interrupted transaction or reconcile a completed operation into Undo history. |
| **Verified backups** | Builds a snapshot in a staging directory and publishes it only after every copy passes size and SHA-256 verification. |
| **Undo** | Stores the latest operations locally and refuses to overwrite files recreated under an original name. |
| **CBZ Builder** | Collects supported images, naturally sorts them, creates a CBZ archive and verifies its ZIP CRC. Image filenames do not need to contain digits for CBZ creation. |
| **Desktop UI** | PySide6 interface with light/dark themes, presets, filtering, drag-and-drop and a local command parser. |

### Important scope notes

- **Renaming is currently number-oriented.** The scanner includes a file when its name (without extension) contains at least one digit, for example `001.jpg`, `page_12.png` or `scan_2024_11.tif`. A file such as `holiday.jpg` is not currently included in the rename list.
- **CBZ collection is broader.** The archive builder includes supported image files even when their names contain no digits.
- FilePilot changes filenames, not file contents. Directories and symbolic links are skipped by the renamer.
- The selected folder is scanned non-recursively by default. Recursive scanning is opt-in.
- The current desktop UI targets Windows 10/11. Core tests use only the Python standard library.

## Requirements

- Windows 10 or Windows 11 for the desktop application.
- Python 3.10 or newer.
- PySide6 (installed from `requirements.txt`).

## Run from source

```powershell
# From the repository directory
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

If PowerShell blocks activation, run the environment's interpreter directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

## Run tests

The core test suite does not need PySide6:

```powershell
py -3 -m unittest discover -v
```

Or install the development extras and use pytest:

```powershell
py -3 -m pip install -e ".[dev]"
py -3 -m pytest -v
```

## Build a Windows executable

Install the build dependencies and run the included script:

```powershell
py -3 -m pip install -r requirements-build.txt
.\build_windows.bat
```

The executable is written to `dist\FilePilot.exe`. It is not committed to the source repository. Building and validating the executable requires Windows; the CI workflow currently validates the Python source and core tests, not a Windows release binary.

## Safety model

File operations can affect valuable personal data. FilePilot is designed to make its actions inspectable and recoverable:

1. Build and review the proposed rename plan.
2. Validate destination names and conflicts before starting.
3. Create and verify a backup snapshot in a staging directory; it is published only when complete.
4. Write a durable transaction manifest before changing filenames.
5. Stage and finalize the batch using temporary names.
6. Record the successful operation for Undo; recover or roll back an interrupted operation on the next launch.

**Back up important data independently before using any bulk file tool.** Start with a small copy of your collection and inspect the preview. A backup stored beside the source files is not a substitute for an independent backup on another drive.

See [Safety and data handling](docs/SAFETY.md) for details and known limitations.

## Repository layout

```text
FilePilot/
├── main.py                  # PySide6 desktop application
├── renamer_core.py          # scanning, planning, transactions, backups, Undo, CBZ
├── test_core.py             # core regression tests
├── docs/
│   ├── ARCHITECTURE.md
│   └── SAFETY.md
├── .github/workflows/ci.yml # source checks on supported Python versions
├── pyproject.toml           # project metadata and tool configuration
├── requirements*.txt        # runtime, build and development dependencies
├── build_windows.bat        # local Windows EXE build helper
├── ROADMAP.md
├── CHANGELOG.md
└── LICENSE
```

The repository intentionally keeps the current two-module application structure for the first source release. A broader package split should happen alongside tests, not as a cosmetic rewrite.

## Documentation

- [Roadmap and Rust migration plan](ROADMAP.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Safety and data handling](docs/SAFETY.md)
- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)
- [AI-assisted development disclosure](AI_DISCLOSURE.md)
- [Русская версия README](README.ru.md)

## Privacy

The current source code does not require a cloud service or transmit filenames to an AI service. The command bar uses a local parser for common Russian and English phrases; it is not a cloud LLM integration. FilePilot does not currently implement telemetry or analytics.

## License

FilePilot is distributed under the [MIT License](LICENSE).
