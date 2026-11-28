<p align="center">
  <img src="docs/badges/filepilot.svg" alt="FilePilot — Move. Rename. Organize." />
</p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.ru.md">Русский</a>
</p>

<p align="center">
  <img src="docs/badges/windows.svg" alt="Windows 10 and 11" width="147" height="32" />
  <img src="docs/badges/python.svg" alt="Python 3.10+" width="130" height="32" />
  <img src="docs/badges/pyside.svg" alt="PySide6" width="113" height="32" />
  <img src="docs/badges/core.svg" alt="Core test suite" width="118" height="32" />
</p>
<p align="center">
  <img src="docs/badges/mit.svg" alt="MIT License" width="116" height="32" />
  <img src="docs/badges/local.svg" alt="Local first" width="116" height="32" />
  <img src="docs/badges/source.svg" alt="Build from source" width="156" height="32" />
</p>

# FilePilot

**A safety-first desktop toolkit for moving, renaming and organizing large batches of files.**

FilePilot turns chaotic folders and numbered file collections into predictable, organized sets. Preview changes before applying them, validate destination names, keep verified backups, recover interrupted operations, undo the latest action and build checked CBZ archives — locally on your machine.

> **Project status:** early public source release · `0.1.0`
>
> The current reference implementation is Python with a PySide6 desktop UI. The gradual Rust-core migration is a roadmap item, not an implemented backend. See [ROADMAP.md](ROADMAP.md).

## What FilePilot can do

| Area | Current behaviour |
| --- | --- |
| **Bulk rename** | Work with numbered filenames: zero-padding, range offsets, sequential numbering, custom templates and version-suffix handling. |
| **Preview and validation** | Build a rename plan before touching files; detect invalid names, duplicate targets and conflicts with files that are not moving. |
| **Transactional rename** | Use a two-phase temporary-name strategy, avoid intentional overwrites and attempt rollback if a filesystem operation fails. |
| **Crash recovery** | Persist an operation manifest before renaming; on the next launch, recover an interrupted transaction or reconcile a completed one into Undo history. |
| **Verified backups** | Build snapshots in a staging directory and publish them only after every copied file passes size and SHA-256 verification. |
| **Undo** | Keep local operation history and refuse to overwrite files recreated under an original name. |
| **CBZ Builder** | Collect supported images, sort them naturally, create a CBZ archive and verify its ZIP CRC. Image names do not need digits for this operation. |
| **Desktop interface** | PySide6 UI with light/dark themes, presets, filtering, drag-and-drop and a local command parser. |

## Important scope notes

- **Renaming is number-oriented in the current release.** The scanner includes regular files whose filename stem contains at least one digit, for example `001.jpg`, `page_12.png` or `scan_2024_11.tif`. A name such as `holiday.jpg` is not currently included in the rename list.
- **CBZ collection is broader.** Supported images can be archived even when their filenames contain no digits.
- FilePilot changes filenames, not file contents. Directories and symbolic links are skipped by the renamer.
- The selected folder is scanned non-recursively by default. Recursive scanning is opt-in.
- The desktop interface targets Windows 10/11. Core tests use only the Python standard library.

## Safety model

File operations can affect valuable personal data. FilePilot is designed to make its actions inspectable and recoverable:

1. Build and review the proposed rename plan.
2. Validate destination names and conflicts before starting.
3. Create and verify a backup snapshot in a staging directory; publish it only when complete.
4. Write a durable transaction manifest before changing filenames.
5. Stage and finalize the batch using temporary names.
6. Record a successful operation for Undo, or attempt recovery/rollback after an interruption.

**Keep an independent backup of important data.** Start with a small copy of your collection and inspect the preview. A backup stored beside the source files is not a substitute for a separate copy on another drive.

See [Safety and data handling](docs/SAFETY.md) for safeguards, limitations and the recommended workflow.

## Requirements

- Windows 10 or Windows 11 for the desktop application.
- Python 3.10 or newer.
- PySide6, installed from `requirements.txt`.

## Run from source

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

When PowerShell blocks environment activation, call its interpreter directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

## Run tests

The core test suite does not require PySide6:

```powershell
py -3 -m unittest discover -v
```

Or install the development extras and run pytest:

```powershell
py -3 -m pip install -e ".[dev]"
py -3 -m pytest -v
```

## Build a Windows executable

On Windows, install the build dependencies and run:

```powershell
py -3 -m pip install -r requirements-build.txt
.\build_windows.bat
```

The executable is written to `dist\FilePilot.exe` and is not committed to the source repository. Building and validating the executable requires Windows. The current CI workflow checks Python compilation and core tests; it does not publish a Windows release binary.

## Repository map

```text
FilePilot/
├── main.py                  # PySide6 desktop application
├── renamer_core.py          # scanning, planning, transactions, backups, Undo, CBZ
├── test_core.py             # core regression tests
├── docs/
│   ├── ARCHITECTURE.md      # module boundaries and transaction lifecycle
│   ├── SAFETY.md            # safeguards and data-handling limitations
│   └── badges/              # locally stored README badge artwork
├── ACCESSIBILITY.md         # accessibility status and feedback
├── CODE_OF_CONDUCT.md       # community standards
├── THIRD_PARTY_NOTICES.md   # dependency license notes
├── .github/workflows/ci.yml # source checks and core tests
├── pyproject.toml           # project metadata and tool configuration
├── requirements*.txt        # runtime, build and development dependencies
├── build_windows.bat        # local Windows executable build helper
├── README.md / README.ru.md
├── ROADMAP.md
├── CHANGELOG.md
└── LICENSE
```

The compact two-module application structure is intentional for the first source release. A broader package split should happen alongside tests, not as a cosmetic rewrite.

## Documentation

- [Roadmap and Rust migration plan](ROADMAP.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Safety and data handling](docs/SAFETY.md)
- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)
- [AI-assisted development disclosure](AI_DISCLOSURE.md)
- [Accessibility](ACCESSIBILITY.md)
- [Code of Conduct](CODE_OF_CONDUCT.md)
- [Third-party notices](THIRD_PARTY_NOTICES.md)
- [Changelog](CHANGELOG.md)

## Privacy

The current source code does not require a cloud service and does not upload file contents or filenames to an AI service. The command bar uses a local parser for common Russian and English phrases; it is not a cloud LLM integration. Telemetry and analytics are not implemented in the current codebase.

## License

FilePilot is distributed under the [MIT License](LICENSE). The license permits use, modification and redistribution, including commercially, subject to its notice-retention terms.

---

## AI-assisted development

Parts of FilePilot's source code and documentation were created or modified with AI assistance using **OpenAI Codex**. AI assistance is not a security audit or a guarantee of correctness; changes remain subject to maintainer review and testing. See [AI_DISCLOSURE.md](AI_DISCLOSURE.md) for details.
