# FilePilot

### Move. Rename. Organize.

A safety-first desktop toolkit for bulk file renaming and archive creation.

> **Source release:** 0.1.0 (early alpha). The Python/PySide6 implementation is the current reference implementation. See [ROADMAP.md](ROADMAP.md) for the planned gradual Rust core migration.

## Features

- Previewable bulk renaming: zero-padding, offsets, sequential numbering and custom templates.
- Conflict validation before filesystem changes.
- Two-phase rename transactions with rollback.
- Durable transaction manifests and startup recovery for interrupted operations.
- SHA-256-verified backup snapshots and Undo history.
- CBZ creation with natural image sorting and ZIP CRC verification.
- PySide6 desktop UI with themes, presets, filtering and drag-and-drop.

## Current limitations

- The rename scanner currently includes regular files whose filename stem contains at least one digit (for example `001.jpg`, `page_12.png`, `scan_2024_11.tif`). A name such as `holiday.jpg` is not currently included in rename plans.
- CBZ creation does include supported images without digits in their names.
- Windows 10/11 is the current desktop target. Core tests use Python's standard library.

## Run from source (Windows)

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

Run core tests:

```powershell
py -3 -m unittest discover -v
```

Build a Windows executable:

```powershell
py -3 -m pip install -r requirements-build.txt
.\build_windows.bat
```

The executable is written to `dist\FilePilot.exe`; binaries and virtual environments do not belong in the source repository.

## Safety

Review the preview before applying changes. Back up important data independently: the default in-folder snapshot is not protection against drive failure. See [docs/SAFETY.md](docs/SAFETY.md).

## Project documents

- [Roadmap and Rust migration plan](ROADMAP.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Safety and data handling](docs/SAFETY.md)
- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)
- [AI-assisted development disclosure](AI_DISCLOSURE.md)
- [Changelog](CHANGELOG.md)
- [Русская версия](README.ru.md)

## AI-assisted development

OpenAI Codex was used during development and preparation of this source release. Parts of the code and documentation were generated or edited with AI assistance. AI output is reviewed and tested but may contain errors; the maintainer remains responsible for the project. FilePilot is not an official OpenAI product and is not endorsed by OpenAI. Details: [AI_DISCLOSURE.md](AI_DISCLOSURE.md).

## License

[MIT](LICENSE) © 2026 raynottt.
