# Contributing

Thanks for considering a contribution to FilePilot.

## Before opening an issue

- Search existing issues for the same bug or feature request.
- Include the FilePilot version, Python version and Windows version when relevant.
- For filesystem bugs, provide a small reproducible example using fake filenames. Do not attach private collections or personal data.

## Development setup

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
python -m unittest discover -v
```

## Pull requests

- Keep changes focused and explain the user-visible behaviour.
- Add regression tests for bug fixes, particularly for conflict handling, rollback, recovery and Undo.
- Never weaken the no-overwrite guarantees to make a test pass.
- Do not commit virtual environments, generated executables, user backups or personal files.
- Update `README.md`, `README.ru.md`, `ROADMAP.md` or `CHANGELOG.md` when behaviour or project direction changes.
- Prefer standard-library code in the core unless a dependency provides a clear benefit.

## Code expectations

- Keep filesystem logic out of Qt widgets and callbacks.
- Keep plans deterministic and side-effect-free.
- Make destructive actions previewable and explicitly confirmed.
- Preserve legacy settings/backup compatibility unless a migration is documented and tested.
- Run `python -m compileall -q main.py renamer_core.py test_core.py` and `python -m unittest discover -v` before submitting.
