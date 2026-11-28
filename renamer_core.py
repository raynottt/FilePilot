from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import uuid
import zipfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence

_DIGITS_RE = re.compile(r"\d+")
_INVALID_WINDOWS_CHARS = re.compile(r'[<>:"/\\|?*]')
_RESERVED_WINDOWS_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff", ".gif", ".avif"}
_INTERNAL_DIRS = {".manga_renamer_backups", "_manga_backups", "_old_versions", "__pycache__", ".git"}
_TEMP_PREFIXES = (".__MANGA_RENAMER_", "__tmp_rename_", "__tmp_undo_")


@dataclass(frozen=True)
class NumberSpan:
    start: int
    end: int
    raw: str


@dataclass(frozen=True)
class FileEntry:
    path: Path
    relative_path: str
    stem: str
    extension: str
    numbers: tuple[NumberSpan, ...]
    version_span: NumberSpan | None = None


@dataclass
class PlanItem:
    entry: FileEntry
    selected: bool
    new_name: str
    status: str
    detail: str = ""

    @property
    def old_path(self) -> Path:
        return self.entry.path

    @property
    def new_path(self) -> Path:
        return self.entry.path.with_name(self.new_name)

    @property
    def changes_name(self) -> bool:
        return self.new_name != self.entry.path.name


@dataclass(frozen=True)
class RenamePair:
    source: Path
    target: Path


@dataclass(frozen=True)
class BackupResult:
    path: Path
    file_count: int
    total_bytes: int


@dataclass(frozen=True)
class CBZBuildResult:
    output_path: Path
    image_count: int
    total_bytes: int
    missing_pages: tuple[int, ...]
    verified: bool


def natural_key(value: str) -> tuple:
    """Sort strings naturally: page2 comes before page10."""
    parts = re.split(r"(\d+)", value.casefold())
    return tuple(int(part) if part.isdigit() else part for part in parts)


def _detect_version_span(stem: str, matches: tuple[NumberSpan, ...]) -> NumberSpan | None:
    """Recognize a trailing _N/-N as a version only when another number precedes it.

    Examples: page_97_2 -> version 2; page_97-3 -> version 3.
    A lone page_2 is still treated as page number 2.
    """
    if len(matches) < 2:
        return None
    last = matches[-1]
    if last.end != len(stem) or last.start == 0:
        return None
    if stem[last.start - 1] not in "_-":
        return None
    previous = matches[-2]
    if previous.end != last.start - 1:
        return None
    # Avoid treating common YYYY_MM date suffixes as page variants.
    try:
        previous_value = int(previous.raw)
        suffix_value = int(last.raw)
        if len(previous.raw) == 4 and 1900 <= previous_value <= 2100 and 1 <= suffix_value <= 12:
            return None
    except ValueError:
        pass
    return last


def _make_entry(path: Path, root: Path) -> FileEntry | None:
    stem = path.stem
    matches = tuple(NumberSpan(m.start(), m.end(), m.group(0)) for m in _DIGITS_RE.finditer(stem))
    if not matches:
        return None
    try:
        relative = str(path.relative_to(root))
    except ValueError:
        relative = path.name
    version_span = _detect_version_span(stem, matches)
    return FileEntry(path=path, relative_path=relative, stem=stem, extension=path.suffix,
                     numbers=matches, version_span=version_span)


def _is_internal_dir(name: str) -> bool:
    return name.casefold() in {item.casefold() for item in _INTERNAL_DIRS}


def scan_files(root: str | Path, recursive: bool = False) -> tuple[list[FileEntry], int]:
    """Find regular files with at least one digit in the filename stem.

    Directories are never renamed. Symlinks and this app's backup/history folders
    are skipped. Returns (entries, inaccessible_items_count).
    """
    root_path = Path(root).expanduser().resolve()
    if not root_path.exists() or not root_path.is_dir():
        raise ValueError("Выбранная папка не существует или недоступна.")

    entries: list[FileEntry] = []
    errors = 0

    if recursive:
        def walk_error(_error: OSError) -> None:
            nonlocal errors
            errors += 1

        for current, dirnames, filenames in os.walk(root_path, topdown=True, followlinks=False, onerror=walk_error):
            current_path = Path(current)
            safe_dirs: list[str] = []
            for dirname in dirnames:
                candidate = current_path / dirname
                try:
                    if not _is_internal_dir(dirname) and not candidate.is_symlink():
                        safe_dirs.append(dirname)
                except OSError:
                    errors += 1
            dirnames[:] = safe_dirs
            for filename in filenames:
                if filename.startswith(_TEMP_PREFIXES):
                    continue
                path = current_path / filename
                try:
                    if path.is_symlink() or not path.is_file():
                        continue
                    entry = _make_entry(path, root_path)
                    if entry:
                        entries.append(entry)
                except OSError:
                    errors += 1
    else:
        try:
            children = list(root_path.iterdir())
        except OSError as exc:
            raise ValueError(f"Не удалось прочитать папку: {exc}") from exc
        for path in children:
            try:
                if path.is_symlink() or not path.is_file() or path.name.startswith(_TEMP_PREFIXES):
                    continue
                entry = _make_entry(path, root_path)
                if entry:
                    entries.append(entry)
            except OSError:
                errors += 1

    entries.sort(key=lambda item: (natural_key(item.relative_path), item.relative_path.casefold(), item.relative_path))
    return entries, errors


def _selected_span(entry: FileEntry, token_mode: str) -> NumberSpan:
    if token_mode == "first":
        return entry.numbers[0]
    if token_mode == "page":
        if entry.version_span is not None:
            return entry.numbers[-2]
        return entry.numbers[-1]
    return entry.numbers[-1]


def _format_number(number: int, original_raw: str, preserve_width: bool, minimum_width: int) -> str:
    if number < 0:
        raise ValueError("Результат меньше нуля. Такое имя не будет создано автоматически.")
    width = max(1, len(original_raw)) if preserve_width else max(1, int(minimum_width))
    return str(number).zfill(width)


def _validate_windows_filename(name: str) -> str | None:
    if not name or name in {".", ".."}:
        return "Получилось пустое или недопустимое имя."
    if _INVALID_WINDOWS_CHARS.search(name):
        return 'Имя содержит запрещённый символ Windows: < > : " / \\ | ? *'
    if any(ord(ch) < 32 for ch in name):
        return "Имя содержит управляющий символ."
    if name.endswith((" ", ".")):
        return "Windows не допускает пробел или точку в конце имени."
    base = name.split(".", 1)[0].upper()
    if base in _RESERVED_WINDOWS_NAMES:
        return f"{base} — зарезервированное системное имя Windows."
    if len(name) > 240:
        return "Имя слишком длинное (более 240 символов)."
    return None


def _path_key(path: Path) -> str:
    return os.path.abspath(str(path)).replace("/", "\\").casefold()


def _version_group_key(entry: FileEntry) -> tuple[str, str, str]:
    if entry.version_span is not None:
        base_stem = entry.stem[:entry.version_span.start - 1]
    else:
        base_stem = entry.stem
    parent = str(Path(entry.relative_path).parent).casefold()
    if parent == ".":
        parent = ""
    return parent, base_stem.casefold(), entry.extension.casefold()


def build_plan(entries: Sequence[FileEntry], selected_paths: set[str], options: dict) -> list[PlanItem]:
    """Create a non-destructive rename preview and mark all conflicts."""
    mode = options.get("mode", "pad")
    token_mode = options.get("token_mode", "page")
    range_enabled = bool(options.get("range_enabled", False))
    range_min = int(options.get("range_min", 0))
    range_max = int(options.get("range_max", 999999999))
    width = max(1, int(options.get("width", 3)))
    preserve_width = bool(options.get("preserve_width", True))
    offset = int(options.get("offset", 1))
    progressive_start = int(options.get("progressive_start", 1))
    progressive_step = int(options.get("progressive_step", 1))
    sequence_start = int(options.get("sequence_start", 1))
    sequence_step = int(options.get("sequence_step", 1))
    template = str(options.get("template", "{prefix}{number:03d}{suffix}{ext}"))
    version_policy = options.get("version_policy", "keep")

    version_groups: dict[tuple[str, str, str], list[FileEntry]] = {}
    for entry in entries:
        version_groups.setdefault(_version_group_key(entry), []).append(entry)

    result: list[PlanItem] = []
    family_indices: dict[tuple[str, str, str] | tuple[str, str], int] = {}
    range_is_valid = range_min <= range_max

    for entry in entries:
        selected = str(entry.path) in selected_paths
        original_name = entry.path.name
        if not selected:
            result.append(PlanItem(entry, False, original_name, "Пропущен", "Снята галочка"))
            continue

        if not range_is_valid and range_enabled:
            result.append(PlanItem(entry, True, original_name, "Ошибка", "Начало диапазона больше конца"))
            continue

        span = _selected_span(entry, token_mode)
        original_number = int(span.raw)
        if range_enabled and not (range_min <= original_number <= range_max):
            result.append(PlanItem(entry, True, original_name, "Вне диапазона", f"Число {original_number} не входит в диапазон"))
            continue

        operation_index = 0
        if mode in {"progressive", "sequence"}:
            family_key = _version_group_key(entry)
            # A base page and its recognized _2/_3 variants are one logical
            # page for sequence/progressive numbering, so variants keep the
            # same page number and retain their suffix. Ordinary files remain
            # independent sequence items.
            if len(version_groups.get(family_key, [])) > 1:
                operation_key: tuple[str, str, str] | tuple[str, str] = family_key
            else:
                operation_key = ("file", entry.relative_path.casefold())
            if operation_key not in family_indices:
                family_indices[operation_key] = len(family_indices)
            operation_index = family_indices[operation_key]

        try:
            if mode == "pad":
                replacement = span.raw.zfill(width)
                new_stem = entry.stem[:span.start] + replacement + entry.stem[span.end:]
                new_name = new_stem + entry.extension
            elif mode == "offset":
                new_number = original_number + offset
                replacement = _format_number(new_number, span.raw, preserve_width, width)
                new_stem = entry.stem[:span.start] + replacement + entry.stem[span.end:]
                new_name = new_stem + entry.extension
            elif mode == "progressive":
                delta = progressive_start + operation_index * progressive_step
                new_number = original_number + delta
                replacement = _format_number(new_number, span.raw, preserve_width, width)
                new_stem = entry.stem[:span.start] + replacement + entry.stem[span.end:]
                new_name = new_stem + entry.extension
            elif mode == "sequence":
                new_number = sequence_start + operation_index * sequence_step
                replacement = _format_number(new_number, span.raw, preserve_width, width)
                new_stem = entry.stem[:span.start] + replacement + entry.stem[span.end:]
                new_name = new_stem + entry.extension
            elif mode == "template":
                before = entry.stem[:span.start]
                after = entry.stem[span.end:]
                new_name = template.format(
                    prefix=before,
                    number=original_number,
                    raw=span.raw,
                    suffix=after,
                    ext=entry.extension,
                    version=entry.version_span.raw if entry.version_span else "",
                )
                if entry.extension and not new_name.casefold().endswith(entry.extension.casefold()):
                    new_name += entry.extension
            else:
                raise ValueError("Неизвестный режим переименования.")

            # Validate before suffix cleanup so a template containing a path
            # separator cannot be silently reduced to a basename by Path.stem.
            invalid_reason = _validate_windows_filename(new_name)
            if invalid_reason:
                result.append(PlanItem(entry, True, original_name, "Конфликт", invalid_reason))
                continue

            # Optional cleanup: remove a trailing _N/-N only when it is the sole
            # file in its page/version family. Multiple versions are never collapsed.
            if version_policy == "collapse_single" and entry.version_span is not None and span != entry.version_span:
                if len(version_groups.get(_version_group_key(entry), [])) == 1:
                    target_stem = Path(new_name).stem
                    target_stem = re.sub(r"[_-]\d+$", "", target_stem)
                    new_name = target_stem + entry.extension

            invalid_reason = _validate_windows_filename(new_name)
            if invalid_reason:
                result.append(PlanItem(entry, True, original_name, "Конфликт", invalid_reason))
            elif new_name == original_name:
                result.append(PlanItem(entry, True, original_name, "Без изменений", "Имя уже соответствует шаблону"))
            else:
                detail = ""
                if entry.version_span is not None and version_policy == "keep":
                    detail = f"Версия _{entry.version_span.raw} сохранена"
                elif entry.version_span is not None and version_policy == "collapse_single":
                    detail = "Одиночный суффикс версии удалён" if new_name != original_name and len(version_groups.get(_version_group_key(entry), [])) == 1 else "Версия сохранена: есть другие варианты"
                result.append(PlanItem(entry, True, new_name, "Готово", detail))
        except (ValueError, KeyError, IndexError, AttributeError) as exc:
            result.append(PlanItem(entry, True, original_name, "Ошибка", str(exc)))

    moving_items = [item for item in result if item.status == "Готово" and item.changes_name]
    destination_groups: dict[str, list[PlanItem]] = {}
    for item in moving_items:
        destination_groups.setdefault(_path_key(item.new_path), []).append(item)

    for group in destination_groups.values():
        if len(group) > 1:
            for item in group:
                item.status = "Конфликт"
                item.detail = "Несколько файлов должны получить одинаковое имя"

    # A target occupied by a file that is not moving blocks the complete
    # dependent chain (e.g. 001->002, 002->003, but 003 is not moving).
    changed = True
    while changed:
        changed = False
        moving_source_keys = {
            _path_key(item.old_path)
            for item in result
            if item.status == "Готово" and item.changes_name
        }
        for item in moving_items:
            if item.status != "Готово":
                continue
            target_key = _path_key(item.new_path)
            try:
                target_exists = item.new_path.exists()
            except OSError:
                target_exists = True
            if target_exists and target_key not in moving_source_keys:
                item.status = "Конфликт"
                item.detail = "Такое имя уже занято файлом, который не переименовывается"
                changed = True

    return result


def _unique_temp_path(original: Path, label: str, transaction_id: str, index: int) -> Path:
    candidate = original.with_name(f".__MANGA_RENAMER_{label}_{transaction_id}_{index}__{original.name}")
    suffix = 0
    while candidate.exists():
        suffix += 1
        candidate = original.with_name(f".__MANGA_RENAMER_{label}_{transaction_id}_{index}_{suffix}__{original.name}")
    return candidate


def _write_json_atomic(file_path: str | Path, payload: dict) -> None:
    """Write JSON via replace so a crash cannot leave a half-written manifest."""
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(path.name + ".tmp")
    with temp_path.open("w", encoding="utf-8", newline="\n") as stream:
        json.dump(payload, stream, ensure_ascii=False, indent=2)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temp_path, path)


def execute_rename_pairs(
    pairs: Sequence[RenamePair],
    transaction_manifest_path: str | Path | None = None,
    transaction_id: str | None = None,
    transaction_metadata: dict | None = None,
) -> list[RenamePair]:
    """Safely rename a batch using a two-phase transaction.

    When ``transaction_manifest_path`` is supplied, a durable manifest is
    written before the first filesystem change. It allows the application to
    roll an interrupted transaction back on the next launch.
    """
    normalized = [RenamePair(Path(p.source), Path(p.target)) for p in pairs if Path(p.source) != Path(p.target)]
    if not normalized:
        return []

    source_keys = [_path_key(pair.source) for pair in normalized]
    target_keys = [_path_key(pair.target) for pair in normalized]
    if len(set(source_keys)) != len(source_keys):
        raise ValueError("В операции обнаружен повторяющийся исходный файл.")
    if len(set(target_keys)) != len(target_keys):
        raise ValueError("Несколько файлов должны получить одинаковое имя. Переименование отменено.")

    source_key_set = set(source_keys)
    for pair in normalized:
        if not pair.source.exists() or not pair.source.is_file():
            raise FileNotFoundError(f"Исходный файл не найден: {pair.source}")
        if not pair.target.parent.exists() or not pair.target.parent.is_dir():
            raise FileNotFoundError(f"Папка назначения не найдена: {pair.target.parent}")
        if pair.target.exists() and _path_key(pair.target) not in source_key_set:
            raise FileExistsError(f"Имя уже занято, файл не будет перезаписан: {pair.target}")

    transaction_id = transaction_id or uuid.uuid4().hex[:12]
    temporary_paths = [_unique_temp_path(pair.source, "TMP", transaction_id, index)
                       for index, pair in enumerate(normalized)]
    manifest_path = Path(transaction_manifest_path) if transaction_manifest_path else None
    manifest: dict | None = None
    if manifest_path is not None:
        manifest = {
            "format": "FilePilotTransaction",
            "version": 1,
            "transaction_id": transaction_id,
            "phase": "staging",
            **(transaction_metadata or {}),
            "pairs": [
                {"source": str(pair.source), "target": str(pair.target), "temporary": str(temp)}
                for pair, temp in zip(normalized, temporary_paths)
            ],
        }
        _write_json_atomic(manifest_path, manifest)

    staged_count = 0
    phase = "staging"

    try:
        for pair, temp_path in zip(normalized, temporary_paths):
            os.rename(pair.source, temp_path)
            staged_count += 1

        phase = "finalizing"
        if manifest is not None and manifest_path is not None:
            manifest["phase"] = phase
            _write_json_atomic(manifest_path, manifest)

        for pair, temp_path in zip(normalized, temporary_paths):
            if pair.target.exists():
                raise FileExistsError(f"Целевое имя неожиданно занято: {pair.target}")
            os.rename(temp_path, pair.target)

        if manifest is not None and manifest_path is not None:
            manifest["phase"] = "completed"
            _write_json_atomic(manifest_path, manifest)
        return normalized

    except Exception as original_error:
        rollback_errors: list[str] = []
        try:
            if phase == "staging":
                for index in range(staged_count - 1, -1, -1):
                    pair = normalized[index]
                    temp_path = temporary_paths[index]
                    if temp_path.exists():
                        if pair.source.exists():
                            rollback_errors.append(f"Исходное имя занято: {pair.source}")
                        else:
                            os.rename(temp_path, pair.source)
            else:
                recovery_sources: list[tuple[Path, Path]] = []
                for index, (pair, temp_path) in enumerate(zip(normalized, temporary_paths)):
                    current = temp_path if temp_path.exists() else (pair.target if pair.target.exists() else None)
                    if current is None:
                        rollback_errors.append(f"Не найден файл для отката: {pair.source}")
                        continue
                    recovery_temp = _unique_temp_path(pair.source, "ROLLBACK", transaction_id, index)
                    os.rename(current, recovery_temp)
                    recovery_sources.append((recovery_temp, pair.source))
                for recovery_temp, original_path in recovery_sources:
                    if original_path.exists():
                        rollback_errors.append(f"Невозможно восстановить, имя занято: {original_path}")
                    else:
                        os.rename(recovery_temp, original_path)
        except Exception as rollback_error:
            rollback_errors.append(str(rollback_error))

        message = f"Переименование не завершено: {original_error}"
        if rollback_errors:
            message += "\n\nАвтоматический откат завершился не полностью:\n" + "\n".join(rollback_errors)
            message += "\nНе удаляйте временные файлы с префиксом .__MANGA_RENAMER_."
        else:
            message += "\nИсходные имена восстановлены."
            if manifest is not None and manifest_path is not None:
                manifest["phase"] = "rolled_back"
                _write_json_atomic(manifest_path, manifest)
        raise RuntimeError(message) from original_error


def recover_interrupted_transaction(manifest_path: str | Path) -> tuple[bool, str]:
    """Roll back an interrupted rename/undo without overwriting any file.

    The manifest is deliberately retained if recovery cannot be completed, so
    the user can inspect it and try again rather than losing the recovery map.
    """
    path = Path(manifest_path)
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
        phase = manifest.get("phase")
        if phase in {"completed", "rolled_back"}:
            return True, f"Транзакция уже находится в состоянии {phase}."
        if phase not in {"staging", "finalizing", "recovering"}:
            return False, "Журнал содержит неизвестную фазу транзакции; автоматическое восстановление остановлено."
        records = manifest.get("pairs")
        if not isinstance(records, list) or not records:
            return False, "В журнале транзакции отсутствует список файлов."

        txid = str(manifest.get("transaction_id") or uuid.uuid4().hex[:12])
        recovery_paths = manifest.get("recovery_paths")
        if not isinstance(recovery_paths, list) or len(recovery_paths) != len(records):
            recovery_paths = [
                str(Path(item["source"]).with_name(
                    f".__MANGA_RENAMER_RECOVERY_{txid}_{index}__{Path(item['source']).name}"
                ))
                for index, item in enumerate(records)
            ]
            manifest["recovery_paths"] = recovery_paths
        original_phase = manifest.get("original_phase") or phase
        manifest["original_phase"] = original_phase
        manifest["phase"] = "recovering"
        _write_json_atomic(path, manifest)

        restored_indices = {int(value) for value in manifest.get("recovery_restored", [])}
        restoring_index = manifest.get("recovery_restoring_index")

        # First move every surviving copy to a unique recovery name. Doing this
        # in a separate pass makes swaps and rename chains safe to roll back.
        for index, item in enumerate(records):
            source = Path(item["source"])
            target = Path(item["target"])
            temporary = Path(item["temporary"])
            recovery = Path(recovery_paths[index])
            if index in restored_indices:
                continue
            if recovery.exists():
                continue
            # A crash may occur immediately after recovery->source but before
            # the progress flag is saved. The explicit in-flight index makes
            # that state distinguishable from an unrelated file at a target.
            if restoring_index == index and source.is_file():
                continue

            if original_phase == "staging":
                current = temporary if temporary.exists() else source
            else:
                current = temporary if temporary.exists() else target

            if not current.exists() or not current.is_file():
                raise FileNotFoundError(f"Не найден файл для восстановления: {source}")
            if current.is_symlink():
                raise RuntimeError(f"Восстановление не будет работать со ссылкой: {current}")
            recovery.parent.mkdir(parents=True, exist_ok=True)
            if recovery.exists():
                raise FileExistsError(f"Временное имя восстановления занято: {recovery}")
            os.rename(current, recovery)

        # All transaction files are now staged away from the original paths.
        for index, item in enumerate(records):
            source = Path(item["source"])
            recovery = Path(recovery_paths[index])
            if index in restored_indices:
                continue
            if recovery.exists():
                if source.exists():
                    raise FileExistsError(
                        f"Исходное имя занято посторонним файлом; он не будет перезаписан: {source}"
                    )
                manifest["recovery_restoring_index"] = index
                _write_json_atomic(path, manifest)
                os.rename(recovery, source)
                restored_indices.add(index)
                manifest["recovery_restored"] = sorted(restored_indices)
                manifest["recovery_restoring_index"] = None
                _write_json_atomic(path, manifest)
            elif restoring_index == index and source.is_file():
                # The previous process completed this one rename but exited
                # before it could persist the completed-index marker.
                restored_indices.add(index)
                manifest["recovery_restored"] = sorted(restored_indices)
                manifest["recovery_restoring_index"] = None
                _write_json_atomic(path, manifest)
            else:
                raise FileNotFoundError(f"Не удалось подтвердить восстановление: {source}")

        manifest["phase"] = "rolled_back"
        _write_json_atomic(path, manifest)
        return True, f"Незавершённая операция отменена; исходные имена восстановлены ({len(records)} файлов)."
    except Exception as exc:
        return False, f"Автоматическое восстановление не завершено: {exc}. Не удаляйте журнал и временные файлы."


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def create_verified_backup(root: str | Path, pairs: Sequence[RenamePair]) -> BackupResult:
    """Create a verified content snapshot before renaming any source file.

    Backups live in .manga_renamer_backups, which scanning deliberately ignores.
    If any file fails size/hash verification the incomplete snapshot is deleted
    and the caller must abort the rename.
    """
    root_path = Path(root).expanduser().resolve()
    if not root_path.is_dir():
        raise ValueError("Папка резервного копирования недоступна.")
    unique_sources: list[Path] = []
    seen: set[str] = set()
    for pair in pairs:
        source = Path(pair.source).resolve()
        try:
            source.relative_to(root_path)
        except ValueError as exc:
            raise ValueError(f"Файл находится вне выбранной папки: {source}") from exc
        key = _path_key(source)
        if key not in seen:
            seen.add(key)
            unique_sources.append(source)

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    snapshot_id = f"{stamp}_{uuid.uuid4().hex[:8]}"
    backup_root = root_path / ".manga_renamer_backups"
    backup_root.mkdir(parents=True, exist_ok=True)
    snapshot_dir = backup_root / snapshot_id
    # Build the snapshot under a clearly incomplete name. The final directory
    # appears only after all files and the manifest have passed verification.
    staging_dir = backup_root / f".{snapshot_id}.incomplete"
    staging_dir.mkdir(parents=False, exist_ok=False)
    manifest_files: list[dict] = []
    total_bytes = 0

    try:
        for source in unique_sources:
            if not source.exists() or not source.is_file():
                raise FileNotFoundError(f"Файл исчез до создания резервной копии: {source}")
            relative = source.relative_to(root_path)
            destination = staging_dir / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
            source_size = source.stat().st_size
            backup_size = destination.stat().st_size
            source_hash = _sha256(source)
            backup_hash = _sha256(destination)
            if source_size != backup_size or source_hash != backup_hash:
                raise IOError(f"Проверка резервной копии не пройдена: {relative}")
            manifest_files.append({
                "original": str(relative),
                "backup": str(relative),
                "size": source_size,
                "sha256": source_hash,
            })
            total_bytes += source_size

        manifest = {
            "format": "MangaRenamerBackup",
            "version": 1,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "root": str(root_path),
            "files": manifest_files,
        }
        manifest_path = staging_dir / "manifest.json"
        temp_manifest = staging_dir / "manifest.json.tmp"
        with temp_manifest.open("w", encoding="utf-8", newline="\n") as stream:
            json.dump(manifest, stream, ensure_ascii=False, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_manifest, manifest_path)

        # Same-volume directory rename is the publication boundary: consumers
        # see either no snapshot or a complete, verifiable snapshot.
        os.replace(staging_dir, snapshot_dir)
        return BackupResult(snapshot_dir, len(manifest_files), total_bytes)
    except Exception:
        shutil.rmtree(staging_dir, ignore_errors=True)
        raise


def verify_backup_snapshot(snapshot_dir: str | Path) -> tuple[bool, str]:
    """Verify every file listed in a backup manifest."""
    folder = Path(snapshot_dir)
    manifest_path = folder / "manifest.json"
    if not manifest_path.is_file():
        return False, "В резервной копии нет manifest.json."
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        files = manifest.get("files", [])
        if not isinstance(files, list) or not files:
            return False, "В манифесте нет файлов."
        for item in files:
            rel = Path(item["backup"])
            if rel.is_absolute() or ".." in rel.parts:
                return False, "Манифест содержит небезопасный путь."
            path = folder / rel
            if path.is_symlink() or not path.is_file():
                return False, f"Файл резервной копии отсутствует или является ссылкой: {rel}"
            if path.stat().st_size != int(item["size"]) or _sha256(path) != item["sha256"]:
                return False, f"Контрольная сумма не совпадает: {rel}"
        return True, f"Проверено файлов: {len(files)}. Контрольные суммы совпадают."
    except Exception as exc:
        return False, f"Не удалось проверить резервную копию: {exc}"


def restore_backup_snapshot(snapshot_dir: str | Path, overwrite: bool = False) -> tuple[int, list[str]]:
    """Restore backup files to their original paths without overwriting by default."""
    folder = Path(snapshot_dir).resolve()
    ok, message = verify_backup_snapshot(folder)
    if not ok:
        raise RuntimeError(message)
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    root_path = Path(manifest["root"]).resolve()
    restored = 0
    skipped: list[str] = []
    for item in manifest["files"]:
        relative = Path(item["original"])
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError("В манифесте найден небезопасный исходный путь.")
        source = folder / item["backup"]
        target = root_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() and not overwrite:
            skipped.append(str(relative))
            continue
        temp_target = target.with_name(f".__MANGA_RENAMER_RESTORE_{uuid.uuid4().hex[:10]}__{target.name}")
        shutil.copy2(source, temp_target)
        if _sha256(temp_target) != item["sha256"]:
            temp_target.unlink(missing_ok=True)
            raise IOError(f"Проверка восстановленного файла не пройдена: {relative}")
        os.replace(temp_target, target)
        restored += 1
    return restored, skipped


class JournalStore:
    """Persistent undo journal stored in the user's application data."""

    def __init__(self, file_path: str | Path, limit: int = 30):
        self.file_path = Path(file_path)
        self.pending_path = self.file_path.with_name("pending_transaction.json")
        self.limit = max(1, limit)
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        self._history: list[dict] = []
        self.load_error: str | None = None
        self._load()

    def _load(self) -> None:
        if not self.file_path.exists():
            self._history = []
            return
        try:
            data = json.loads(self.file_path.read_text(encoding="utf-8"))
            history = data.get("history", []) if isinstance(data, dict) else []
            self._history = [item for item in history if isinstance(item, dict)][-self.limit:]
        except Exception as exc:
            self._history = []
            self.load_error = str(exc)

    def _save(self) -> None:
        payload = {"version": 2, "history": self._history[-self.limit:]}
        _write_json_atomic(self.file_path, payload)

    def record(
        self,
        pairs: Sequence[RenamePair],
        backup_snapshot: str | None = None,
        transaction_id: str | None = None,
    ) -> None:
        if not pairs:
            return
        transaction_id = transaction_id or uuid.uuid4().hex
        if any(item.get("transaction_id") == transaction_id for item in self._history):
            return
        record = {
            "id": transaction_id,
            "transaction_id": transaction_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "count": len(pairs),
            "backup_snapshot": backup_snapshot,
            "pairs": [{"source": str(pair.source), "target": str(pair.target)} for pair in pairs],
        }
        self._history.append(record)
        self._history = self._history[-self.limit:]
        self._save()

    def execute_rename(self, pairs: Sequence[RenamePair], backup_snapshot: str | None = None) -> list[RenamePair]:
        """Execute and journal a rename as one recoverable application operation."""
        transaction_id = uuid.uuid4().hex[:12]
        try:
            executed = execute_rename_pairs(
                pairs,
                transaction_manifest_path=self.pending_path,
                transaction_id=transaction_id,
                transaction_metadata={"operation": "rename", "backup_snapshot": backup_snapshot},
            )
        except Exception:
            try:
                pending = json.loads(self.pending_path.read_text(encoding="utf-8"))
                if pending.get("phase") == "rolled_back":
                    self.pending_path.unlink(missing_ok=True)
            except Exception:
                pass
            raise
        self.record(executed, backup_snapshot=backup_snapshot, transaction_id=transaction_id)
        self.pending_path.unlink(missing_ok=True)
        return executed

    def recover_pending_transaction(self) -> str | None:
        """Reconcile a completed operation or roll back an interrupted one."""
        if not self.pending_path.exists():
            return None
        try:
            manifest = json.loads(self.pending_path.read_text(encoding="utf-8"))
            phase = manifest.get("phase")
            operation = manifest.get("operation", "rename")
            transaction_id = str(manifest.get("transaction_id", ""))
            if phase == "completed":
                if operation == "rename":
                    pairs = [RenamePair(Path(item["source"]), Path(item["target"])) for item in manifest["pairs"]]
                    self.record(
                        pairs,
                        backup_snapshot=manifest.get("backup_snapshot"),
                        transaction_id=transaction_id,
                    )
                    message = "Предыдущая операция была завершена до закрытия приложения; она добавлена в историю Undo."
                elif operation == "undo":
                    undo_id = manifest.get("undo_record_id")
                    if self._history and self._history[-1].get("id") == undo_id:
                        self._history.pop()
                        self._save()
                    message = "Предыдущая операция Undo была завершена и синхронизирована с историей."
                else:
                    return "Журнал содержит неизвестный тип завершённой операции. Файл журнала сохранён для проверки."
                self.pending_path.unlink(missing_ok=True)
                return message
            if phase == "rolled_back":
                self.pending_path.unlink(missing_ok=True)
                return "Незавершённая операция уже была отменена; журнал очищен."
            recovered, message = recover_interrupted_transaction(self.pending_path)
            if recovered:
                self.pending_path.unlink(missing_ok=True)
            return message
        except Exception as exc:
            return f"Не удалось обработать журнал незавершённой операции: {exc}. Журнал сохранён."

    def last(self) -> dict | None:
        return self._history[-1] if self._history else None

    def undo_last(self) -> list[RenamePair]:
        record = self.last()
        if not record:
            raise ValueError("В журнале нет операции для отмены.")
        reverse_pairs = [RenamePair(Path(item["target"]), Path(item["source"]))
                         for item in record.get("pairs", [])]
        transaction_id = uuid.uuid4().hex[:12]
        try:
            executed = execute_rename_pairs(
                reverse_pairs,
                transaction_manifest_path=self.pending_path,
                transaction_id=transaction_id,
                transaction_metadata={"operation": "undo", "undo_record_id": record.get("id")},
            )
        except Exception:
            try:
                pending = json.loads(self.pending_path.read_text(encoding="utf-8"))
                if pending.get("phase") == "rolled_back":
                    self.pending_path.unlink(missing_ok=True)
            except Exception:
                pass
            raise
        self._history.pop()
        self._save()
        self.pending_path.unlink(missing_ok=True)
        return executed

    def undo_description(self) -> str:
        record = self.last()
        if not record:
            return ""
        try:
            timestamp = datetime.fromisoformat(record["timestamp"]).astimezone().strftime("%d.%m.%Y %H:%M")
        except Exception:
            timestamp = "дата неизвестна"
        backup_suffix = " · backup есть" if record.get("backup_snapshot") else ""
        return f"{record.get('count', 0)} файлов · {timestamp}{backup_suffix}"


def collect_image_files(root: str | Path, recursive: bool = False) -> list[Path]:
    """Collect all images for CBZ, including files without numeric names."""
    root_path = Path(root).expanduser().resolve()
    if not root_path.is_dir():
        raise ValueError("Папка с изображениями недоступна.")
    images: list[Path] = []
    if recursive:
        for current, dirnames, filenames in os.walk(root_path, topdown=True, followlinks=False):
            current_path = Path(current)
            dirnames[:] = [d for d in dirnames if not _is_internal_dir(d) and not (current_path / d).is_symlink()]
            for filename in filenames:
                path = current_path / filename
                try:
                    if (not path.is_symlink() and path.is_file() and not path.name.startswith(_TEMP_PREFIXES)
                            and path.suffix.casefold() in IMAGE_EXTENSIONS):
                        images.append(path)
                except OSError:
                    continue
    else:
        for path in root_path.iterdir():
            try:
                if (path.is_file() and not path.is_symlink() and not path.name.startswith(_TEMP_PREFIXES)
                        and path.suffix.casefold() in IMAGE_EXTENSIONS):
                    images.append(path)
            except OSError:
                continue
    images.sort(key=lambda path: (natural_key(str(path.relative_to(root_path))), str(path).casefold()))
    return images


def _comic_number(path: Path) -> int | None:
    entry = _make_entry(path, path.parent)
    if not entry:
        return None
    span = _selected_span(entry, "page")
    try:
        return int(span.raw)
    except ValueError:
        return None


def build_cbz(root: str | Path, output_path: str | Path, recursive: bool = False,
              overwrite: bool = False) -> CBZBuildResult:
    """Build and CRC-verify a CBZ atomically; original images are never modified."""
    root_path = Path(root).expanduser().resolve()
    output = Path(output_path).expanduser().resolve()
    if output.suffix.casefold() != ".cbz":
        output = output.with_suffix(".cbz")
    if not output.parent.is_dir():
        raise ValueError("Папка для сохранения CBZ не существует.")
    if output.exists() and not overwrite:
        raise FileExistsError(f"Архив уже существует: {output}")

    images = collect_image_files(root_path, recursive=recursive)
    if not images:
        raise ValueError("В выбранной папке не найдено изображений для CBZ.")

    numbers = sorted({number for number in (_comic_number(path) for path in images) if number is not None})
    missing: list[int] = []
    if numbers:
        # Warn about gaps only for a plausible page-number sequence; avoid an
        # enormous warning if a title contains years or large catalog numbers.
        if numbers[-1] - numbers[0] <= 5000:
            present = set(numbers)
            missing = [number for number in range(numbers[0], numbers[-1] + 1) if number not in present]

    temp_output = output.with_name(f".__MANGA_RENAMER_CBZ_{uuid.uuid4().hex[:10]}.tmp")
    total_bytes = 0
    try:
        with zipfile.ZipFile(temp_output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=3) as archive:
            archive.comment = b"Created by FilePilot - source files were not modified."
            for index, path in enumerate(images, start=1):
                arcname = f"{index:06d}_{path.name}"
                archive.write(path, arcname=arcname)
                total_bytes += path.stat().st_size
        with zipfile.ZipFile(temp_output, "r") as archive:
            bad_member = archive.testzip()
            if bad_member is not None:
                raise IOError(f"Проверка CBZ не пройдена: повреждённая запись {bad_member}")
            if len(archive.infolist()) != len(images):
                raise IOError("Проверка CBZ не пройдена: количество страниц не совпадает.")

        if overwrite:
            os.replace(temp_output, output)
        else:
            # Reserve the destination atomically to avoid clobbering a file
            # created by another process between the initial check and commit.
            descriptor = os.open(output, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(descriptor)
            try:
                os.replace(temp_output, output)
            except Exception:
                output.unlink(missing_ok=True)
                raise
        return CBZBuildResult(output, len(images), total_bytes, tuple(missing), True)
    except Exception:
        temp_output.unlink(missing_ok=True)
        raise
