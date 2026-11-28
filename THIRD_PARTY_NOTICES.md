# Third-party notices

FilePilot's original source code and documentation in this repository are distributed under the MIT License in [LICENSE](LICENSE). That license does not replace the separate terms that apply to third-party packages or Qt components.

The project declares the following direct packages in its dependency files. Version ranges are intentionally used instead of a lockfile, so the exact installed versions and their bundled components can differ between environments.

| Component | Where it is used | License / terms |
| --- | --- | --- |
| [PySide6](https://pypi.org/project/PySide6/) | Runtime desktop UI; `requirements.txt` | PySide6 wheels are marked LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only; Qt also offers commercial licensing. Review the selected license and the terms for the exact Qt modules you use. See the [Qt for Python licensing overview](https://doc.qt.io/qtforpython-6/) and [Qt licensing details](https://doc.qt.io/qt-6/licensing.html). |
| [PyInstaller](https://pyinstaller.org/en/stable/license.html) | Optional Windows executable packaging; `requirements-build.txt` | GPLv2 with a bootloader exception; selected files use Apache-2.0. See the upstream license page and source `COPYING.txt`. |
| [pytest](https://pytest.org/en/latest/license.html) | Optional test tooling; `requirements-dev.txt` | MIT |
| [Ruff](https://github.com/astral-sh/ruff/blob/main/LICENSE) | Optional lint tooling; `requirements-dev.txt` | MIT |
| [setuptools](https://pypi.org/project/setuptools/) | Python package build backend; `pyproject.toml` | MIT |
| [wheel](https://pypi.org/project/wheel/) | Python package build tooling; `pyproject.toml` | MIT |

## Redistribution notes

- Review the license files and notices shipped with the exact package versions used for a release. Transitive dependencies may carry additional terms.
- PySide6/Qt licensing is separate from FilePilot's MIT license. Before distributing a packaged application, review the applicable Qt licensing terms and all obligations for the Qt modules and binaries included in that build.
- PyInstaller's exception applies to using it to bundle applications; it does not remove the license obligations of FilePilot's other dependencies.
- Keep third-party copyright and license notices with redistributed components where their licenses require it.

This file is a dependency summary, not legal advice or a substitute for inspecting the actual release bundle.
