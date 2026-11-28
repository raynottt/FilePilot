# Safety and data handling

FilePilot can rename many files in one operation. Review every plan and keep independent backups of valuable data.

## Current safeguards

- The rename planner validates destination names and checks for duplicate or occupied destinations before execution.
- A selected folder is scanned non-recursively by default; recursive scanning requires an explicit UI option.
- Directories and symbolic links are skipped by the renamer.
- The default backup option builds a snapshot in a hidden incomplete staging directory and publishes it under its final name only after every copy passes size and SHA-256 checks. A power loss during copying can leave an incomplete staging directory, but it will not appear as a valid backup snapshot.
- Renaming uses a two-phase temporary-name transaction so swaps and chains do not depend on sequential destination availability.
- The operation manifest is written before the first filesystem change. If the process is interrupted, the next launch attempts to restore original paths.
- Undo refuses to overwrite a file recreated at an original name.
- CBZ output is written to a temporary archive and checked with ZIP CRC before it is committed.

## Important limitations

- The current scanner includes regular files whose filename stem contains at least one digit. Non-numeric names are not currently part of a rename plan.
- Automatic recovery is best-effort. Hardware failure, filesystem corruption, a disconnected drive, external modifications or insufficient permissions can prevent it from completing safely.
- If recovery reports that it could not complete, do not delete the pending transaction manifest or temporary files. Preserve the source folder and contact the maintainers with the log/manifest details after removing personal paths and filenames.
- The in-folder backup snapshot is on the same storage device as the source by default. It protects against some software mistakes, not drive failure.
- A file may be locked or changed by another program between preview and execution. Close programs that are modifying the selected collection.

## Recommended workflow

1. Make an independent copy of the folder or confirm that a separate backup exists.
2. Start with a small test folder containing representative filenames.
3. Review the full preview, especially conflicts and version suffixes.
4. Keep verified backups enabled for important data.
5. Do not close the application while an operation is running.
6. After a large batch, inspect the output before deleting any original backups.

## Local data

The current source code does not upload file contents or filenames. The command parser is local; there is no cloud LLM integration or telemetry in the current implementation. Backup and Undo data are written to local application/folder paths.
