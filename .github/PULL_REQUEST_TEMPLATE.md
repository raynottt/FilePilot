## Summary

## Changes
-

## Validation
- [ ] `python -m compileall -q main.py renamer_core.py test_core.py`
- [ ] `python -m unittest discover -v`
- [ ] Added or updated regression tests where needed
- [ ] Updated documentation / changelog if behaviour changed

## Safety review
- [ ] No unexpected file overwrite or data deletion paths
- [ ] Rename/recovery/Undo behaviour remains covered by tests
- [ ] No user data, backups, virtual environments or generated binaries included
