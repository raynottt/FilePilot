# Accessibility

FilePilot aims to make file-management workflows understandable and usable by as many people as possible. Accessibility improvements should preserve the project's core safety requirements: preview before changes, clear confirmation, and recoverable operations.

## Current status

The application uses a PySide6 desktop interface. No formal accessibility conformance audit has been completed, and this repository does not claim WCAG conformance or verified compatibility with every screen reader, Windows accessibility setting, or input device.

## Areas to improve

Accessibility-related work should consider:

- keyboard access to common workflows and a clearly visible focus indicator;
- meaningful names and descriptions for controls, tables, status messages, and icons;
- readable contrast in both light and dark themes;
- Windows display scaling, text size, and high-contrast settings;
- screen-reader announcements for validation errors, progress, completion, and recovery warnings;
- avoiding colour as the only way to communicate conflicts, errors, or operation state.

## Reporting an issue

Open a GitHub issue and include:

- FilePilot version or commit and Windows version;
- the affected screen or control;
- the input method and exact steps that make the issue reproducible;
- display scaling and theme settings, where relevant;
- screen-reader name and version, if applicable.

Do not attach private collections, real filenames, or personal paths. A small example using disposable files is preferred.
