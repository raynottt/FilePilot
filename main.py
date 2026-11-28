from __future__ import annotations

import html
import re
import sys
from pathlib import Path

from PySide6.QtCore import (
    QEasingCurve,
    QEvent,
    QPropertyAnimation,
    QSettings,
    QStandardPaths,
    Qt,
    QThread,
    QUrl,
    Signal,
)
from PySide6.QtGui import QColor, QDesktopServices, QFont
from PySide6.QtWidgets import (
    QApplication,
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGraphicsDropShadowEffect,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from renamer_core import (
    BackupResult,
    CBZBuildResult,
    JournalStore,
    PlanItem,
    RenamePair,
    build_cbz,
    build_plan,
    create_verified_backup,
    scan_files,
)


DARK_QSS = r"""
QMainWindow, QWidget#Root {
    background: qradialgradient(cx:0.50, cy:0.10, radius:1.15, fx:0.50, fy:0.10,
        stop:0 #15141d, stop:0.45 #0b0b10, stop:1 #08080a);
    color: #f4f4f5;
}
QWidget { color: #f4f4f5; font-family: "Segoe UI Variable", "Segoe UI", sans-serif; font-size: 10pt; }
QLabel { background: transparent; }
QLabel#Muted { color: #777783; }
QLabel#TinyMuted { color: #62626e; font-size: 8.5pt; }
QLabel#CountPill {
    color: #e4e4e7; background: rgba(255,255,255,0.055);
    border: 1px solid rgba(255,255,255,0.075); border-radius: 14px;
    padding: 6px 11px; font-weight: 650;
}
QLabel#FolderPath { color: #8f8f9b; font-size: 9pt; }
QLabel#Metric { color: #858590; font-size: 9pt; }
QLabel#Status { color: #9999a5; font-size: 9pt; }
QLabel#EmptyTitle { color: #f4f4f5; font-size: 20pt; font-weight: 650; letter-spacing: -0.5px; }
QLabel#EmptySubtitle { color: #858590; font-size: 10pt; }
QFrame#Header { background: transparent; }
QFrame#CommandDock {
    background: rgba(25,25,33,0.92);
    border: 1px solid rgba(255,255,255,0.075); border-radius: 22px;
}
QFrame#CommandDock[focused="true"] { border: 1px solid rgba(167,139,250,0.78); }
QFrame#Drawer {
    background: rgba(21,21,28,0.98);
    border: 1px solid rgba(255,255,255,0.08); border-radius: 18px;
}
QFrame#DropZone {
    background: rgba(255,255,255,0.012);
    border: 1px dashed rgba(255,255,255,0.10); border-radius: 24px;
}
QFrame#FileRow {
    background: rgba(255,255,255,0.018);
    border: 1px solid rgba(255,255,255,0.018); border-radius: 13px;
}
QFrame#FileRow:hover {
    background: rgba(255,255,255,0.055);
    border: 1px solid rgba(255,255,255,0.055);
}
QListWidget#FileList { background: transparent; border: none; outline: none; }
QListWidget#FileList::item { background: transparent; border: none; padding: 0; }
QListWidget#FileList::item:selected { background: transparent; }
QLineEdit, QComboBox, QSpinBox {
    background: rgba(255,255,255,0.045); color: #f4f4f5;
    border: 1px solid rgba(255,255,255,0.075); border-radius: 10px;
    padding: 8px 10px; min-height: 20px; selection-background-color: #51418a;
}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus { border: 1px solid rgba(167,139,250,0.75); }
QLineEdit#CommandInput { background: transparent; border: none; padding: 11px 8px; font-size: 10.5pt; }
QLineEdit#CommandInput:focus { border: none; }
QComboBox::drop-down { border: none; width: 24px; }
QComboBox QAbstractItemView {
    background: #191922; color: #f4f4f5; border: 1px solid #343440;
    selection-background-color: #41365f; border-radius: 8px; padding: 5px;
}
QSpinBox::up-button, QSpinBox::down-button { width: 16px; background: transparent; border: none; }
QCheckBox { spacing: 7px; color: #d4d4d8; }
QCheckBox::indicator { width: 16px; height: 16px; border-radius: 5px; border: 1px solid #565663; background: #17171e; }
QCheckBox::indicator:checked { background: #8b72e8; border: 1px solid #a18bfa; }
QPushButton {
    background: rgba(255,255,255,0.045); color: #d4d4d8;
    border: 1px solid rgba(255,255,255,0.06); border-radius: 11px;
    padding: 8px 12px; font-weight: 580;
}
QPushButton:hover { background: rgba(255,255,255,0.09); border-color: rgba(255,255,255,0.12); color: #fff; }
QPushButton:pressed { background: rgba(255,255,255,0.12); }
QPushButton:disabled { color: #575762; background: rgba(255,255,255,0.018); border-color: transparent; }
QPushButton#IconButton { background: transparent; border: none; color: #a1a1aa; padding: 8px 10px; }
QPushButton#IconButton:hover { color: #fff; background: rgba(255,255,255,0.075); }
QPushButton#PrimaryButton {
    color: #fff; background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #8067df, stop:1 #624ac5);
    border: 1px solid rgba(195,180,255,0.35); border-radius: 14px; padding: 11px 19px; font-weight: 700;
}
QPushButton#PrimaryButton:hover { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #957ef0, stop:1 #7158d8); }
QPushButton#PrimaryButton:disabled { color: #77718d; background: #292535; border-color: #34303e; }
QPushButton#Preset {
    background: rgba(255,255,255,0.035); color: #a1a1aa; border: 1px solid rgba(255,255,255,0.055);
    border-radius: 12px; padding: 7px 12px; font-size: 9pt;
}
QPushButton#Preset:hover { color: #f4f4f5; background: rgba(167,139,250,0.12); border-color: rgba(167,139,250,0.22); }
QPushButton#SecondaryAccent { color: #c4b5fd; background: rgba(139,114,232,0.10); border-color: rgba(167,139,250,0.17); }
QProgressBar { background: rgba(255,255,255,0.05); border: none; border-radius: 3px; max-height: 4px; }
QProgressBar::chunk { background: #9b84f4; border-radius: 3px; }
QScrollArea { background: transparent; border: none; }
QScrollBar:vertical { background: transparent; width: 8px; margin: 3px 0 3px 0; }
QScrollBar::handle:vertical { background: rgba(255,255,255,0.15); border-radius: 4px; min-height: 26px; }
QScrollBar::handle:vertical:hover { background: rgba(255,255,255,0.25); }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QFrame#BadgeReady { background: rgba(52,211,153,0.10); border: 1px solid rgba(52,211,153,0.10); border-radius: 9px; }
QLabel#BadgeReady { color: #6ee7b7; font-size: 8.5pt; }
QFrame#BadgeConflict { background: rgba(248,113,113,0.10); border: 1px solid rgba(248,113,113,0.12); border-radius: 9px; }
QLabel#BadgeConflict { color: #fca5a5; font-size: 8.5pt; }
QFrame#BadgeNeutral { background: rgba(161,161,170,0.08); border: 1px solid rgba(161,161,170,0.08); border-radius: 9px; }
QLabel#BadgeNeutral { color: #a1a1aa; font-size: 8.5pt; }
"""

LIGHT_QSS = r"""
QMainWindow, QWidget#Root {
    background: qradialgradient(cx:0.50, cy:0.08, radius:1.15, fx:0.50, fy:0.08,
        stop:0 #ffffff, stop:0.46 #f7f7fa, stop:1 #eeeeF3);
    color: #202027;
}
QWidget { color: #202027; font-family: "Segoe UI Variable", "Segoe UI", sans-serif; font-size: 10pt; }
QLabel { background: transparent; }
QLabel#Muted { color: #858590; }
QLabel#TinyMuted { color: #9a9aa3; font-size: 8.5pt; }
QLabel#CountPill { color: #3f3f46; background: rgba(255,255,255,0.72); border: 1px solid rgba(24,24,27,0.08); border-radius: 14px; padding: 6px 11px; font-weight: 650; }
QLabel#FolderPath { color: #858590; font-size: 9pt; }
QLabel#Metric { color: #858590; font-size: 9pt; }
QLabel#Status { color: #777780; font-size: 9pt; }
QLabel#EmptyTitle { color: #202027; font-size: 20pt; font-weight: 650; letter-spacing: -0.5px; }
QLabel#EmptySubtitle { color: #858590; font-size: 10pt; }
QFrame#Header { background: transparent; }
QFrame#CommandDock { background: rgba(255,255,255,0.86); border: 1px solid rgba(24,24,27,0.09); border-radius: 22px; }
QFrame#CommandDock[focused="true"] { border: 1px solid rgba(124,96,220,0.62); }
QFrame#Drawer { background: rgba(255,255,255,0.94); border: 1px solid rgba(24,24,27,0.09); border-radius: 18px; }
QFrame#DropZone { background: rgba(255,255,255,0.25); border: 1px dashed rgba(24,24,27,0.13); border-radius: 24px; }
QFrame#FileRow { background: rgba(255,255,255,0.52); border: 1px solid rgba(24,24,27,0.018); border-radius: 13px; }
QFrame#FileRow:hover { background: rgba(255,255,255,0.94); border: 1px solid rgba(24,24,27,0.055); }
QListWidget#FileList { background: transparent; border: none; outline: none; }
QListWidget#FileList::item { background: transparent; border: none; padding: 0; }
QListWidget#FileList::item:selected { background: transparent; }
QLineEdit, QComboBox, QSpinBox { background: rgba(255,255,255,0.86); color: #27272f; border: 1px solid rgba(24,24,27,0.10); border-radius: 10px; padding: 8px 10px; min-height: 20px; selection-background-color: #e4dcff; }
QLineEdit:focus, QComboBox:focus, QSpinBox:focus { border: 1px solid rgba(124,96,220,0.60); }
QLineEdit#CommandInput { background: transparent; border: none; padding: 11px 8px; font-size: 10.5pt; }
QLineEdit#CommandInput:focus { border: none; }
QComboBox::drop-down { border: none; width: 24px; }
QComboBox QAbstractItemView { background: #fff; color: #27272f; border: 1px solid #e4e4e7; selection-background-color: #eee9ff; border-radius: 8px; padding: 5px; }
QSpinBox::up-button, QSpinBox::down-button { width: 16px; background: transparent; border: none; }
QCheckBox { spacing: 7px; color: #52525b; }
QCheckBox::indicator { width: 16px; height: 16px; border-radius: 5px; border: 1px solid #c4c4cc; background: #fff; }
QCheckBox::indicator:checked { background: #8066dc; border: 1px solid #8066dc; }
QPushButton { background: rgba(255,255,255,0.64); color: #52525b; border: 1px solid rgba(24,24,27,0.08); border-radius: 11px; padding: 8px 12px; font-weight: 580; }
QPushButton:hover { background: #fff; border-color: rgba(24,24,27,0.15); color: #202027; }
QPushButton:pressed { background: #f0eef5; }
QPushButton:disabled { color: #b2b2b9; background: rgba(255,255,255,0.4); border-color: transparent; }
QPushButton#IconButton { background: transparent; border: none; color: #777780; padding: 8px 10px; }
QPushButton#IconButton:hover { color: #202027; background: rgba(24,24,27,0.055); }
QPushButton#PrimaryButton { color: #fff; background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #846de0, stop:1 #6b54c8); border: 1px solid rgba(124,96,220,0.25); border-radius: 14px; padding: 11px 19px; font-weight: 700; }
QPushButton#PrimaryButton:hover { background: #8e78e8; }
QPushButton#PrimaryButton:disabled { color: #aaa4bf; background: #e6e2ef; border-color: #e6e2ef; }
QPushButton#Preset { background: rgba(255,255,255,0.55); color: #777780; border: 1px solid rgba(24,24,27,0.07); border-radius: 12px; padding: 7px 12px; font-size: 9pt; }
QPushButton#Preset:hover { color: #5b43b4; background: #fff; border-color: rgba(124,96,220,0.22); }
QPushButton#SecondaryAccent { color: #694fc4; background: rgba(124,96,220,0.09); border-color: rgba(124,96,220,0.16); }
QProgressBar { background: rgba(24,24,27,0.06); border: none; border-radius: 3px; max-height: 4px; }
QProgressBar::chunk { background: #876ce4; border-radius: 3px; }
QScrollArea { background: transparent; border: none; }
QScrollBar:vertical { background: transparent; width: 8px; margin: 3px 0 3px 0; }
QScrollBar::handle:vertical { background: rgba(24,24,27,0.16); border-radius: 4px; min-height: 26px; }
QScrollBar::handle:vertical:hover { background: rgba(24,24,27,0.24); }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QFrame#BadgeReady { background: rgba(16,185,129,0.09); border: 1px solid rgba(16,185,129,0.10); border-radius: 9px; }
QLabel#BadgeReady { color: #15845e; font-size: 8.5pt; }
QFrame#BadgeConflict { background: rgba(239,68,68,0.08); border: 1px solid rgba(239,68,68,0.10); border-radius: 9px; }
QLabel#BadgeConflict { color: #bc3f4b; font-size: 8.5pt; }
QFrame#BadgeNeutral { background: rgba(113,113,122,0.08); border: 1px solid rgba(113,113,122,0.08); border-radius: 9px; }
QLabel#BadgeNeutral { color: #777780; font-size: 8.5pt; }
"""


class ScanWorker(QThread):
    result_ready = Signal(object, int)
    error = Signal(str)

    def __init__(self, folder: str, recursive: bool):
        super().__init__()
        self.folder = folder
        self.recursive = recursive

    def run(self) -> None:
        try:
            entries, errors = scan_files(self.folder, self.recursive)
            self.result_ready.emit(entries, errors)
        except Exception as exc:
            self.error.emit(str(exc))


class RenameWorker(QThread):
    result_ready = Signal(object, str)
    error = Signal(str)

    def __init__(self, folder: str, pairs: list[RenamePair], create_backup: bool, journal: JournalStore):
        super().__init__()
        self.folder = folder
        self.pairs = pairs
        self.create_backup = create_backup
        self.journal = journal

    def run(self) -> None:
        backup_path = ""
        try:
            if self.create_backup:
                backup: BackupResult = create_verified_backup(self.folder, self.pairs)
                backup_path = str(backup.path)
            executed = self.journal.execute_rename(self.pairs, backup_snapshot=backup_path or None)
            self.result_ready.emit(executed, backup_path)
        except Exception as exc:
            if backup_path:
                self.error.emit(f"{exc}\n\nРезервная копия сохранена: {backup_path}")
            else:
                self.error.emit(str(exc))


class UndoWorker(QThread):
    result_ready = Signal(object)
    error = Signal(str)

    def __init__(self, journal: JournalStore):
        super().__init__()
        self.journal = journal

    def run(self) -> None:
        try:
            executed = self.journal.undo_last()
            self.result_ready.emit(executed)
        except Exception as exc:
            self.error.emit(str(exc))


class CBZWorker(QThread):
    result_ready = Signal(object)
    error = Signal(str)

    def __init__(self, folder: str, output: str, recursive: bool, overwrite: bool):
        super().__init__()
        self.folder = folder
        self.output = output
        self.recursive = recursive
        self.overwrite = overwrite

    def run(self) -> None:
        try:
            result = build_cbz(self.folder, self.output, self.recursive, self.overwrite)
            self.result_ready.emit(result)
        except Exception as exc:
            self.error.emit(str(exc))


def make_label(text: str, object_name: str | None = None) -> QLabel:
    label = QLabel(text)
    if object_name:
        label.setObjectName(object_name)
    return label


def make_spin(minimum: int, maximum: int, value: int) -> QSpinBox:
    spin = QSpinBox()
    spin.setRange(minimum, maximum)
    spin.setValue(value)
    spin.setKeyboardTracking(False)
    return spin


def file_glyph(extension: str) -> str:
    ext = extension.casefold()
    if ext in {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff", ".gif", ".avif"}:
        return "▧"
    if ext in {".cbz", ".zip", ".cbr", ".rar"}:
        return "▤"
    if ext in {".pdf", ".doc", ".docx", ".txt"}:
        return "▤"
    if ext in {".mp4", ".mkv", ".mov"}:
        return "▷"
    return "◇"


def make_diff_html(old_name: str, new_name: str, dark: bool) -> str:
    """Highlight only the changed filename segment; mute the extension."""
    old_path, new_path = Path(old_name), Path(new_name)
    old_stem, old_ext = old_path.stem, old_path.suffix
    new_stem, new_ext = new_path.stem, new_path.suffix
    old_low = old_stem.casefold()
    new_low = new_stem.casefold()
    prefix = 0
    while prefix < min(len(old_stem), len(new_stem)) and old_low[prefix] == new_low[prefix]:
        prefix += 1
    suffix = 0
    while (suffix < len(old_stem) - prefix and suffix < len(new_stem) - prefix
           and old_low[-(suffix + 1)] == new_low[-(suffix + 1)]):
        suffix += 1
    middle_end = len(new_stem) - suffix if suffix else len(new_stem)
    middle = new_stem[prefix:middle_end]
    base = new_stem[:prefix]
    tail = new_stem[middle_end:]
    if old_name == new_name:
        base, middle, tail = new_stem, "", ""
    tint_bg = "rgba(139,114,232,0.19)" if dark else "rgba(124,96,220,0.12)"
    tint_fg = "#d6ccff" if dark else "#6b54c8"
    text_fg = "#fafafa" if dark else "#27272f"
    muted = "#696975" if dark else "#a1a1aa"
    parent = "" if str(new_path.parent) == "." else str(new_path.parent).replace("\\", "/") + "/"
    result = f'<span style="color:{muted}">{html.escape(parent)}</span><span style="color:{text_fg}">{html.escape(base)}</span>'
    if middle:
        result += f'<span style="background-color:{tint_bg};color:{tint_fg};border-radius:4px;padding:1px 2px">{html.escape(middle)}</span>'
    result += f'<span style="color:{text_fg}">{html.escape(tail)}</span>'
    result += f'<span style="color:{muted}">{html.escape(new_ext)}</span>'
    return result


class FileRow(QFrame):
    toggled = Signal(str, bool)

    def __init__(self, item: PlanItem, dark: bool):
        super().__init__()
        self.item = item
        self.setObjectName("FileRow")
        self.setMinimumHeight(46)
        self.setMaximumHeight(50)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 5, 12, 5)
        layout.setSpacing(10)

        self.check = QCheckBox()
        self.check.setChecked(item.selected)
        self.check.setToolTip("Включить или исключить файл из операции")
        self.check.toggled.connect(lambda checked: self.toggled.emit(str(item.entry.path), checked))
        layout.addWidget(self.check)

        glyph = make_label(file_glyph(item.entry.extension), "Muted")
        glyph.setFixedWidth(19)
        glyph.setAlignment(Qt.AlignmentFlag.AlignCenter)
        glyph.setStyleSheet("font-size: 14pt; color: #9a91b8;")
        layout.addWidget(glyph)

        old = make_label(html.escape(item.entry.relative_path))
        old.setTextFormat(Qt.TextFormat.RichText)
        old.setStyleSheet("color: #777783; font-family: Consolas, 'Cascadia Code', monospace; font-size: 9pt;")
        old.setToolTip(item.entry.relative_path)
        old.setMinimumWidth(80)
        layout.addWidget(old, 5)

        arrow = make_label("→", "Muted")
        arrow.setAlignment(Qt.AlignmentFlag.AlignCenter)
        arrow.setFixedWidth(18)
        layout.addWidget(arrow)

        new_relative = str(Path(item.entry.relative_path).with_name(item.new_name))
        new_label = make_label(make_diff_html(item.entry.relative_path, new_relative, dark))
        new_label.setTextFormat(Qt.TextFormat.RichText)
        new_label.setStyleSheet("font-family: Consolas, 'Cascadia Code', monospace; font-size: 9pt;")
        new_label.setToolTip(item.detail or new_relative)
        new_label.setMinimumWidth(80)
        layout.addWidget(new_label, 5)

        if item.status == "Готово":
            badge_obj, badge_text = "BadgeReady", "Готово"
        elif item.status in {"Конфликт", "Ошибка"}:
            badge_obj, badge_text = "BadgeConflict", item.status
        else:
            badge_obj, badge_text = "BadgeNeutral", item.status
        badge = QFrame()
        badge.setObjectName(badge_obj)
        badge_layout = QHBoxLayout(badge)
        badge_layout.setContentsMargins(8, 3, 8, 3)
        badge_label = make_label(badge_text, badge_obj)
        badge_layout.addWidget(badge_label)
        badge.setToolTip(item.detail or item.status)
        layout.addWidget(badge, 0, Qt.AlignmentFlag.AlignRight)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("FilePilot — Move. Rename. Organize.")
        self.setMinimumSize(900, 610)
        screen = QApplication.primaryScreen()
        if screen:
            available = screen.availableGeometry()
            self.resize(min(1440, max(900, available.width() - 44)),
                        min(920, max(610, available.height() - 44)))
        else:
            self.resize(1240, 800)
        self.setAcceptDrops(True)

        # Keep the legacy settings namespace so existing installations retain their preferences.
        self.settings = QSettings("MangaTools", "MangaRenamer")
        data_root = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation)
        self.journal = JournalStore(Path(data_root) / "history.json")
        self._startup_recovery_message = self.journal.recover_pending_transaction()

        self.folder = ""
        self.entries = []
        self.plan: list[PlanItem] = []
        self.selected_paths: set[str] = set()
        self.pending_selection: set[str] | None = None
        self._updating_rows = False
        self._busy = False
        self._dark = self.settings.value("dark_theme", True, type=bool)
        self.scan_worker: ScanWorker | None = None
        self.rename_worker: RenameWorker | None = None
        self.undo_worker: UndoWorker | None = None
        self.cbz_worker: CBZWorker | None = None
        self._scan_after_rename = False
        self._scan_after_undo = False
        self._drawer_animation: QPropertyAnimation | None = None

        self._build_ui()
        self._apply_theme()
        self._restore_settings()
        self._update_undo_button()
        if self._startup_recovery_message:
            self.status_label.setText(self._startup_recovery_message)
        if self.journal.load_error:
            self.status_label.setText("Журнал отмены повреждён или недоступен. Новые операции будут записываться отдельно.")

    # ------------------------------------------------------------------ UI
    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("Root")
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(28, 22, 28, 20)
        outer.setSpacing(12)

        # Minimal header: file count, active folder, and compact actions.
        header = QHBoxLayout()
        header.setSpacing(7)
        self.count_pill = make_label("0 files", "CountPill")
        header.addWidget(self.count_pill)
        self.folder_label = make_label("Папка не выбрана", "FolderPath")
        self.folder_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        header.addWidget(self.folder_label, 1)

        self.add_button = QPushButton("＋ Add")
        self.add_button.setObjectName("IconButton")
        self.add_button.setToolTip("Добавить папку или выбрать файлы")
        self.add_button.clicked.connect(self._show_add_menu)
        header.addWidget(self.add_button)

        self.cbz_button = QPushButton("▤ CBZ")
        self.cbz_button.setObjectName("IconButton")
        self.cbz_button.setToolTip("Собрать изображения в Comic Book ZIP")
        self.cbz_button.clicked.connect(self._start_cbz)
        header.addWidget(self.cbz_button)

        self.backup_button = QPushButton("⌂ Backup")
        self.backup_button.setObjectName("IconButton")
        self.backup_button.setToolTip("Открыть проверенные резервные копии")
        self.backup_button.clicked.connect(self._open_backups)
        header.addWidget(self.backup_button)

        self.undo_button = QPushButton("↶ Undo")
        self.undo_button.setObjectName("IconButton")
        self.undo_button.clicked.connect(self._start_undo)
        header.addWidget(self.undo_button)

        self.clear_button = QPushButton("× Clear")
        self.clear_button.setObjectName("IconButton")
        self.clear_button.clicked.connect(self._clear)
        header.addWidget(self.clear_button)

        self.theme_button = QPushButton("◐")
        self.theme_button.setObjectName("IconButton")
        self.theme_button.setToolTip("Переключить светлую/тёмную тему")
        self.theme_button.clicked.connect(self._toggle_theme)
        header.addWidget(self.theme_button)
        outer.addLayout(header)

        content_row = QHBoxLayout()
        content_row.setSpacing(12)
        outer.addLayout(content_row, 1)

        # Main canvas.
        main_column = QVBoxLayout()
        main_column.setSpacing(10)
        content_row.addLayout(main_column, 1)

        list_top = QHBoxLayout()
        self.metrics_label = make_label("Перетащи папку или выбери файлы, чтобы начать.", "Metric")
        list_top.addWidget(self.metrics_label, 1)
        self.filter_edit = QLineEdit()
        self.filter_edit.setFixedWidth(220)
        self.filter_edit.setPlaceholderText("⌕  Фильтр файлов")
        self.filter_edit.textChanged.connect(self._apply_filter)
        list_top.addWidget(self.filter_edit)
        self.select_all_button = QPushButton("Выбрать все")
        self.select_all_button.setObjectName("IconButton")
        self.select_all_button.clicked.connect(lambda: self._set_all_selected(True))
        list_top.addWidget(self.select_all_button)
        self.clear_selection_button = QPushButton("Снять")
        self.clear_selection_button.setObjectName("IconButton")
        self.clear_selection_button.clicked.connect(lambda: self._set_all_selected(False))
        list_top.addWidget(self.clear_selection_button)
        main_column.addLayout(list_top)

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.hide()
        main_column.addWidget(self.progress)

        self.file_list = QListWidget()
        self.file_list.setObjectName("FileList")
        self.file_list.setSpacing(5)
        self.file_list.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.file_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.file_list.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        main_column.addWidget(self.file_list, 1)

        self.empty_state = QFrame()
        self.empty_state.setObjectName("DropZone")
        empty_layout = QVBoxLayout(self.empty_state)
        empty_layout.setContentsMargins(30, 50, 30, 50)
        empty_layout.setSpacing(12)
        empty_layout.addStretch(1)
        empty_icon = make_label("✳", "Muted")
        empty_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_icon.setStyleSheet("font-size: 30pt; color: #9b84f4;")
        empty_layout.addWidget(empty_icon)
        title = make_label("Drop files anywhere to start", "EmptyTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(title)
        subtitle = make_label("Перетащи сюда папку или изображения. Исходники останутся нетронутыми.", "EmptySubtitle")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setWordWrap(True)
        empty_layout.addWidget(subtitle)
        self.empty_choose_button = QPushButton("Выбрать папку")
        self.empty_choose_button.setObjectName("SecondaryAccent")
        self.empty_choose_button.clicked.connect(self._choose_folder)
        empty_layout.addWidget(self.empty_choose_button, 0, Qt.AlignmentFlag.AlignHCenter)
        empty_layout.addStretch(1)
        main_column.addWidget(self.empty_state, 1)

        self.status_label = make_label("Готов к работе. Выбери папку, перетащи её в окно или добавь файлы.", "Status")
        self.status_label.setWordWrap(True)
        main_column.addWidget(self.status_label)

        # Progressive-disclosure drawer with detailed controls.
        self.drawer = QFrame()
        self.drawer.setObjectName("Drawer")
        self.drawer.setMinimumWidth(0)
        self.drawer.setMaximumWidth(0)
        self.drawer.setVisible(False)
        self.drawer.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        drawer_outer = QVBoxLayout(self.drawer)
        drawer_outer.setContentsMargins(16, 14, 16, 14)
        drawer_outer.setSpacing(10)
        drawer_head = QHBoxLayout()
        drawer_head.addWidget(make_label("Расширенные правила", "SectionTitle"), 1)
        close_drawer = QPushButton("×")
        close_drawer.setObjectName("IconButton")
        close_drawer.clicked.connect(self._toggle_drawer)
        drawer_head.addWidget(close_drawer)
        drawer_outer.addLayout(drawer_head)

        drawer_scroll = QScrollArea()
        drawer_scroll.setWidgetResizable(True)
        drawer_content = QWidget()
        form = QFormLayout(drawer_content)
        form.setContentsMargins(0, 0, 0, 0)
        form.setHorizontalSpacing(10)
        form.setVerticalSpacing(10)

        self.mode_combo = QComboBox()
        self.mode_combo.addItem("Ведущие нули", "pad")
        self.mode_combo.addItem("Сдвиг на ±N", "offset")
        self.mode_combo.addItem("Пошаговый сдвиг", "progressive")
        self.mode_combo.addItem("Нумерация по порядку", "sequence")
        self.mode_combo.addItem("Свой шаблон", "template")
        self.mode_combo.currentIndexChanged.connect(self._refresh_plan)
        form.addRow("Режим", self.mode_combo)

        self.token_combo = QComboBox()
        self.token_combo.addItem("Номер страницы (умно)", "page")
        self.token_combo.addItem("Первое число", "first")
        self.token_combo.addItem("Последнее число", "last")
        self.token_combo.currentIndexChanged.connect(self._refresh_plan)
        form.addRow("Число в имени", self.token_combo)

        self.range_check = QCheckBox("Ограничить диапазоном")
        self.range_check.stateChanged.connect(self._refresh_plan)
        form.addRow(self.range_check)
        range_row = QHBoxLayout()
        self.range_from = make_spin(0, 999999999, 72)
        self.range_to = make_spin(0, 999999999, 120)
        self.range_from.valueChanged.connect(self._refresh_plan)
        self.range_to.valueChanged.connect(self._refresh_plan)
        range_row.addWidget(self.range_from)
        range_row.addWidget(make_label("—", "Muted"))
        range_row.addWidget(self.range_to)
        form.addRow("Диапазон", range_row)

        self.pad_width = make_spin(1, 12, 3)
        self.pad_width.valueChanged.connect(self._refresh_plan)
        form.addRow("Цифр минимум", self.pad_width)

        self.preserve_width_check = QCheckBox("Сохранять исходную разрядность при сдвиге")
        self.preserve_width_check.setChecked(True)
        self.preserve_width_check.stateChanged.connect(self._refresh_plan)
        form.addRow(self.preserve_width_check)
        self.offset_spin = make_spin(-999999999, 999999999, 1)
        self.offset_spin.valueChanged.connect(self._refresh_plan)
        form.addRow("Сдвиг", self.offset_spin)

        self.progressive_start = make_spin(-999999, 999999, 1)
        self.progressive_step = make_spin(-999999, 999999, 1)
        self.progressive_start.valueChanged.connect(self._refresh_plan)
        self.progressive_step.valueChanged.connect(self._refresh_plan)
        form.addRow("Первый сдвиг", self.progressive_start)
        form.addRow("Шаг сдвига", self.progressive_step)

        self.sequence_start = make_spin(0, 999999999, 1)
        self.sequence_step = make_spin(-999999, 999999, 1)
        self.sequence_start.valueChanged.connect(self._refresh_plan)
        self.sequence_step.valueChanged.connect(self._refresh_plan)
        form.addRow("Старт нумерации", self.sequence_start)
        form.addRow("Шаг нумерации", self.sequence_step)

        self.template_edit = QLineEdit("{prefix}{number:03d}{suffix}{ext}")
        self.template_edit.editingFinished.connect(self._refresh_plan)
        form.addRow("Шаблон", self.template_edit)
        template_hint = make_label("{prefix} {number:03d} {suffix} {ext} {raw} {version}", "TinyMuted")
        template_hint.setWordWrap(True)
        form.addRow(template_hint)

        self.version_combo = QComboBox()
        self.version_combo.addItem("Сохранять _2 / _3 (безопасно)", "keep")
        self.version_combo.addItem("Убирать одиночный суффикс версии", "collapse_single")
        self.version_combo.currentIndexChanged.connect(self._refresh_plan)
        form.addRow("Версии страниц", self.version_combo)

        self.recursive_check = QCheckBox("Включать подпапки при сканировании и CBZ")
        self.recursive_check.stateChanged.connect(self._on_recursive_changed)
        form.addRow(self.recursive_check)
        self.backup_check = QCheckBox("Создавать и проверять резервную копию перед изменениями")
        self.backup_check.setChecked(True)
        form.addRow(self.backup_check)

        drawer_scroll.setWidget(drawer_content)
        drawer_outer.addWidget(drawer_scroll, 1)
        content_row.addWidget(self.drawer)

        # Quick actions + floating command dock.
        presets = QHBoxLayout()
        presets.setSpacing(7)
        presets.addStretch(1)
        for text, callback in [
            ("✦ Auto-Clean", self._preset_autoclean),
            ("001  Leading zeros", self._preset_padding),
            ("＋ Offset", lambda: self._preset_offset(1)),
            ("↗ Sequence", self._preset_sequence),
        ]:
            button = QPushButton(text)
            button.setObjectName("Preset")
            button.clicked.connect(callback)
            presets.addWidget(button)
        presets.addStretch(1)
        outer.addLayout(presets)

        self.command_dock = QFrame()
        self.command_dock.setObjectName("CommandDock")
        self.command_dock.setProperty("focused", False)
        dock_shadow = QGraphicsDropShadowEffect(self.command_dock)
        dock_shadow.setBlurRadius(34)
        dock_shadow.setOffset(0, 9)
        dock_shadow.setColor(QColor("#000000" if self._dark else "#777777"))
        self.command_dock.setGraphicsEffect(dock_shadow)
        dock_layout = QHBoxLayout(self.command_dock)
        dock_layout.setContentsMargins(13, 8, 9, 8)
        dock_layout.setSpacing(8)
        self.command_input = QLineEdit()
        self.command_input.setObjectName("CommandInput")
        self.command_input.setPlaceholderText("Опиши переименование: «добавь нули до 3 цифр» · «сдвинь 72–120 на +1»")
        self.command_input.returnPressed.connect(self._run_command)
        self.command_input.installEventFilter(self)
        dock_layout.addWidget(self.command_input, 1)
        self.rules_button = QPushButton("☷")
        self.rules_button.setObjectName("IconButton")
        self.rules_button.setToolTip("Расширенные правила")
        self.rules_button.clicked.connect(self._toggle_drawer)
        dock_layout.addWidget(self.rules_button)
        self.rename_button = QPushButton("Переименовать")
        self.rename_button.setObjectName("PrimaryButton")
        self.rename_button.setEnabled(False)
        self.rename_button.clicked.connect(self._start_rename)
        dock_layout.addWidget(self.rename_button)
        outer.addWidget(self.command_dock)

        self._show_empty_state()

    # -------------------------------------------------------------- settings
    def _apply_theme(self) -> None:
        self.setStyleSheet(DARK_QSS if self._dark else LIGHT_QSS)
        self.theme_button.setToolTip("Переключить тему")
        self._refresh_rows_only()

    def _toggle_theme(self) -> None:
        self._dark = not self._dark
        self.settings.setValue("dark_theme", self._dark)
        self._apply_theme()
        if self.folder:
            self._refresh_plan()

    def _restore_settings(self) -> None:
        last_folder = self.settings.value("last_folder", "", type=str)
        recursive = self.settings.value("recursive", False, type=bool)
        backup = self.settings.value("auto_backup", True, type=bool)
        self.recursive_check.setChecked(recursive)
        self.backup_check.setChecked(backup)
        if last_folder and Path(last_folder).is_dir():
            self.folder = last_folder
            self.folder_label.setText(last_folder)
            self.status_label.setText("Последняя папка восстановлена. Сканирование запустится после открытия.")
            self._start_scan()

    def _save_settings(self) -> None:
        self.settings.setValue("last_folder", self.folder)
        self.settings.setValue("recursive", self.recursive_check.isChecked())
        self.settings.setValue("auto_backup", self.backup_check.isChecked())

    # --------------------------------------------------------------- folder
    def _show_add_menu(self) -> None:
        menu = QMenu(self)
        menu.addAction("Открыть папку…", self._choose_folder)
        menu.addAction("Добавить файлы…", self._add_files)
        menu.addSeparator()
        menu.addAction("Пересканировать", self._start_scan)
        menu.exec(self.add_button.mapToGlobal(self.add_button.rect().bottomLeft()))

    def _choose_folder(self) -> None:
        start = self.folder or str(Path.home())
        chosen = QFileDialog.getExistingDirectory(self, "Выбрать папку с файлами", start)
        if chosen:
            self.folder = chosen
            self.pending_selection = None
            self.folder_label.setText(chosen)
            self._save_settings()
            self._start_scan()

    def _add_files(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(self, "Выбрать файлы", self.folder or str(Path.home()), "Все файлы (*.*)")
        if not files:
            return
        parents = {str(Path(path).resolve().parent) for path in files}
        if len(parents) != 1:
            QMessageBox.warning(self, "Разные папки", "Для безопасного пакетного режима выбери файлы из одной папки.")
            return
        self.folder = next(iter(parents))
        self.pending_selection = {str(Path(path).resolve()) for path in files}
        self.folder_label.setText(self.folder)
        self._save_settings()
        self._start_scan()

    def _clear(self) -> None:
        if self._busy:
            return
        self.folder = ""
        self.entries = []
        self.plan = []
        self.selected_paths = set()
        self.pending_selection = None
        self.folder_label.setText("Папка не выбрана")
        self.file_list.clear()
        self.count_pill.setText("0 files")
        self.metrics_label.setText("Перетащи папку или выбери файлы, чтобы начать.")
        self.status_label.setText("Список очищен. Файлы на диске не затронуты.")
        self.rename_button.setEnabled(False)
        self.settings.setValue("last_folder", "")
        self._show_empty_state()

    def _on_recursive_changed(self, _state: int) -> None:
        self._save_settings()
        if self.folder and not self._busy:
            self._start_scan()

    def _start_scan(self) -> None:
        if not self.folder:
            return
        if not Path(self.folder).is_dir():
            QMessageBox.warning(self, "Папка недоступна", "Выбранная папка больше не существует или недоступна.")
            self._clear()
            return
        self._set_busy(True, "Сканирую названия файлов…")
        self.entries = []
        self.plan = []
        self.selected_paths.clear()
        self.file_list.clear()
        self._show_empty_state(scanning=True)
        self.scan_worker = ScanWorker(self.folder, self.recursive_check.isChecked())
        self.scan_worker.result_ready.connect(self._scan_completed)
        self.scan_worker.error.connect(self._scan_failed)
        self.scan_worker.finished.connect(self._scan_thread_finished)
        self.scan_worker.start()

    def _scan_thread_finished(self) -> None:
        self.scan_worker = None
        self._set_busy(False)

    def _scan_completed(self, entries: list, errors: int) -> None:
        self.entries = entries
        if self.pending_selection is not None:
            self.selected_paths = {str(entry.path) for entry in entries if str(entry.path) in self.pending_selection}
            self.pending_selection = None
        else:
            self.selected_paths = {str(entry.path) for entry in entries}
        self._refresh_plan()
        if not entries:
            self.status_label.setText("Файлы с цифрами в имени не найдены. Папки программа не переименовывает.")
        elif errors:
            self.status_label.setText(f"Найдено {len(entries)} файлов. Некоторые элементы не удалось проверить: {errors}.")
        else:
            where = "включая подпапки" if self.recursive_check.isChecked() else "только в выбранной папке"
            self.status_label.setText(f"Найдено {len(entries)} файлов с цифрами · {where}. Проверь предпросмотр.")
        self.count_pill.setText(f"{len(entries):,} files".replace(",", " "))
        self.folder_label.setText(self.folder)
        self._save_settings()

    def _scan_failed(self, error: str) -> None:
        self.status_label.setText("Сканирование не удалось.")
        self._show_empty_state()
        QMessageBox.critical(self, "Ошибка сканирования", error)

    # --------------------------------------------------------------- preview
    def _options(self) -> dict:
        return {
            "mode": self.mode_combo.currentData(),
            "token_mode": self.token_combo.currentData(),
            "range_enabled": self.range_check.isChecked(),
            "range_min": self.range_from.value(),
            "range_max": self.range_to.value(),
            "width": self.pad_width.value(),
            "preserve_width": self.preserve_width_check.isChecked(),
            "offset": self.offset_spin.value(),
            "progressive_start": self.progressive_start.value(),
            "progressive_step": self.progressive_step.value(),
            "sequence_start": self.sequence_start.value(),
            "sequence_step": self.sequence_step.value(),
            "template": self.template_edit.text(),
            "version_policy": self.version_combo.currentData(),
        }

    def _refresh_plan(self, *_args) -> None:
        if not self.entries:
            self.plan = []
            self.rename_button.setEnabled(False)
            return
        self.plan = build_plan(self.entries, self.selected_paths, self._options())
        self._populate_file_list()
        ready = self._ready_count()
        conflicts = self._conflict_count()
        selected = sum(1 for item in self.plan if item.selected)
        excluded = sum(1 for item in self.plan if item.status == "Вне диапазона")
        parts = [f"{len(self.entries)} файлов", f"{selected} выбрано", f"{ready} изменений"]
        if conflicts:
            parts.append(f"{conflicts} конфликтов")
        if excluded:
            parts.append(f"{excluded} вне диапазона")
        self.metrics_label.setText("  ·  ".join(parts))
        self.rename_button.setText(f"Переименовать · {ready}")
        self.rename_button.setEnabled(not self._busy and ready > 0 and conflicts == 0)
        self._show_empty_state()

    def _populate_file_list(self) -> None:
        self._updating_rows = True
        self.file_list.setUpdatesEnabled(False)
        self.file_list.clear()
        for plan_item in self.plan:
            item = QListWidgetItem()
            item.setSizeHint(self._row_size_hint())
            self.file_list.addItem(item)
            row_widget = FileRow(plan_item, self._dark)
            row_widget.toggled.connect(self._on_row_toggled)
            item.setData(Qt.ItemDataRole.UserRole, plan_item.entry.relative_path.casefold())
            self.file_list.setItemWidget(item, row_widget)
            if self.file_list.count() <= 28:
                fade = QGraphicsOpacityEffect(row_widget)
                row_widget.setGraphicsEffect(fade)
                animation = QPropertyAnimation(fade, b"opacity", row_widget)
                animation.setDuration(170)
                animation.setStartValue(0.58)
                animation.setEndValue(1.0)
                animation.setEasingCurve(QEasingCurve.Type.OutCubic)
                animation.start()
                row_widget._appear_animation = animation
        self.file_list.setUpdatesEnabled(True)
        self._updating_rows = False
        self._apply_filter()

    @staticmethod
    def _row_size_hint():
        from PySide6.QtCore import QSize
        return QSize(0, 48)

    def _refresh_rows_only(self) -> None:
        if self.plan and hasattr(self, "file_list"):
            self._populate_file_list()

    def _on_row_toggled(self, path: str, checked: bool) -> None:
        if self._updating_rows:
            return
        if checked:
            self.selected_paths.add(path)
        else:
            self.selected_paths.discard(path)
        self._refresh_plan()

    def _set_all_selected(self, selected: bool) -> None:
        if not self.entries or self._busy:
            return
        self.selected_paths = {str(entry.path) for entry in self.entries} if selected else set()
        self._refresh_plan()

    def _apply_filter(self, _text: str = "") -> None:
        query = self.filter_edit.text().strip().casefold()
        for index in range(self.file_list.count()):
            item = self.file_list.item(index)
            path = item.data(Qt.ItemDataRole.UserRole) or ""
            plan = self.plan[index] if index < len(self.plan) else None
            names = ""
            if plan:
                names = f"{plan.entry.relative_path} {plan.new_name} {plan.status} {plan.detail}".casefold()
            item.setHidden(bool(query) and query not in path and query not in names)

    def _ready_count(self) -> int:
        return sum(1 for item in self.plan if item.status == "Готово" and item.changes_name)

    def _conflict_count(self) -> int:
        return sum(1 for item in self.plan if item.status in {"Конфликт", "Ошибка"})

    def _show_empty_state(self, scanning: bool = False) -> None:
        is_empty = not self.entries
        self.empty_state.setVisible(is_empty)
        self.file_list.setVisible(not is_empty)
        if scanning:
            self.empty_state.setVisible(False)
            self.file_list.setVisible(True)

    # ---------------------------------------------------------- command parser
    def _run_command(self) -> None:
        text = self.command_input.text().strip().casefold()
        if not text:
            return
        if "auto-clean" in text or "автоочист" in text:
            self._preset_autoclean()
            return
        version_only = (
            any(word in text for word in (
                "убери одиночный _2", "убрать одиночный _2", "убери _2", "убрать _2",
                "remove _2", "strip _2", "свернуть версии", "убери суффикс версии",
            ))
            or (any(token in text for token in ("_2", "_3", "-2", "-3"))
                and any(word in text for word in ("убери", "убрать", "удали", "удалить", "remove", "strip")))
        )
        if version_only and not any(word in text for word in ("нули", "цифр", "сдвиг", "сдвинь", "последователь", "по порядку", "пошаг")):
            self.version_combo.setCurrentIndex(self.version_combo.findData("collapse_single"))
            self._refresh_plan()
            self.status_label.setText("Режим версий обновлён: удаляется только одиночный суффикс _2/_3, остальные варианты сохраняются.")
            return
        range_match = re.search(r"(?:с|от)\s*(\d+)\s*(?:по|до|[-–—])\s*(\d+)", text)
        if not range_match:
            range_match = re.search(r"(\d+)\s*(?:по|до|[-–—])\s*(\d+)", text)
        if range_match:
            low, high = map(int, range_match.groups())
            self.range_from.setValue(low)
            self.range_to.setValue(high)
            self.range_check.setChecked(True)

        width_match = re.search(r"(?:до|на|в)\s*(\d+)\s*(?:цифр|знак|разряд)", text)
        example_width = re.search(r"(?:чтобы было|получилось|например)\s*[\"']?(\d{2,})", text)
        wants_padding = any(word in text for word in ("нол", "цифр", "формат", "padding", "pad"))
        if width_match and wants_padding:
            self.mode_combo.setCurrentIndex(self.mode_combo.findData("pad"))
            self.pad_width.setValue(max(1, min(12, int(width_match.group(1)))))
        elif example_width and any(word in text for word in ("нол", "0", "добавь", "добавить")):
            self.mode_combo.setCurrentIndex(self.mode_combo.findData("pad"))
            self.pad_width.setValue(max(1, min(12, len(example_width.group(1)))))
        elif any(word in text for word in ("пошаг", "прогрессив", "progressive", "по очереди", "поочередно")) or re.search(r"[+]\s*1\s*[;, ]+[+]\s*2\s*[;, ]+[+]\s*3", text):
            self.mode_combo.setCurrentIndex(self.mode_combo.findData("progressive"))
            first_match = re.search(r"(?:старт|начни|первый)\s*(?:с|на)?\s*([+-]?\d+)", text)
            step_match = re.search(r"шаг\s*([+-]?\d+)", text)
            if first_match:
                self.progressive_start.setValue(int(first_match.group(1)))
            if step_match:
                self.progressive_step.setValue(int(step_match.group(1)))
        elif any(word in text for word in ("последовательно", "по порядку", "sequence", "нумеруй")):
            self.mode_combo.setCurrentIndex(self.mode_combo.findData("sequence"))
            start_match = re.search(r"(?:старт|начни|с)\s*([+-]?\d+)", text)
            step_match = re.search(r"шаг\s*([+-]?\d+)", text)
            if start_match:
                self.sequence_start.setValue(int(start_match.group(1)))
            if step_match:
                self.sequence_step.setValue(int(step_match.group(1)))
        else:
            delta_match = re.search(r"(?:сдвиг|сдвинь|прибавь|добавь|увеличь|сделай|сделать|на)\s*([+-]?\s*\d+)", text)
            subtract_match = re.search(r"(?:убери|вычти|уменьши)\s*(\d+)", text)
            if subtract_match:
                delta = -int(subtract_match.group(1))
                self.mode_combo.setCurrentIndex(self.mode_combo.findData("offset"))
                self.offset_spin.setValue(delta)
            elif delta_match:
                delta = int(delta_match.group(1).replace(" ", ""))
                self.mode_combo.setCurrentIndex(self.mode_combo.findData("offset"))
                self.offset_spin.setValue(delta)
            elif any(word in text for word in ("нол", "padding", "pad", "добавь 0", "добавить 0", "добавь ноль")):
                self.mode_combo.setCurrentIndex(self.mode_combo.findData("pad"))
                self.pad_width.setValue(3)
            else:
                QMessageBox.information(
                    self, "Команда не распознана",
                    "Пока поддерживаются локальные команды:\n\n"
                    "• добавь нули до 3 цифр\n• сдвинь с 72 по 120 на +1\n"
                    "• убери 5 с 32 по 84\n• пошагово: старт +1, шаг +1\n"
                    "• нумеруй по порядку: старт 1, шаг 1\n• убери одиночный _2",
                )
                return

        if version_only or any(word in text for word in ("убери _2", "убрать _2", "одиночн", "свернуть верси")):
            self.version_combo.setCurrentIndex(self.version_combo.findData("collapse_single"))
        self._refresh_plan()
        self.status_label.setText("Команда применена локально. Это локальный разбор фраз, без отправки имён файлов в облако.")

    def _preset_autoclean(self) -> None:
        self.mode_combo.setCurrentIndex(self.mode_combo.findData("pad"))
        self.pad_width.setValue(3)
        self.version_combo.setCurrentIndex(self.version_combo.findData("collapse_single"))
        self.status_label.setText("Auto-Clean: форматирование до 3 цифр и удаление только одиночных суффиксов версий.")
        self._refresh_plan()

    def _preset_padding(self) -> None:
        self.mode_combo.setCurrentIndex(self.mode_combo.findData("pad"))
        self.pad_width.setValue(3)
        self.version_combo.setCurrentIndex(self.version_combo.findData("keep"))
        self._refresh_plan()

    def _preset_offset(self, delta: int) -> None:
        self.mode_combo.setCurrentIndex(self.mode_combo.findData("offset"))
        self.offset_spin.setValue(delta)
        self._refresh_plan()

    def _preset_sequence(self) -> None:
        self.mode_combo.setCurrentIndex(self.mode_combo.findData("sequence"))
        self.sequence_start.setValue(1)
        self.sequence_step.setValue(1)
        self._refresh_plan()

    # --------------------------------------------------------------- drawer
    def _toggle_drawer(self) -> None:
        opening = not self.drawer.isVisible()
        if self._drawer_animation:
            self._drawer_animation.stop()
        if opening:
            self.drawer.setVisible(True)
            self.drawer.setMaximumWidth(0)
            target = 350
            start = 0
        else:
            target = 0
            start = self.drawer.width()
        animation = QPropertyAnimation(self.drawer, b"maximumWidth", self)
        animation.setDuration(230)
        animation.setStartValue(start)
        animation.setEndValue(target)
        animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        if not opening:
            animation.finished.connect(lambda: self.drawer.setVisible(False))
        animation.start()
        self._drawer_animation = animation

    def eventFilter(self, watched, event):  # noqa: N802 - Qt naming convention
        if watched is getattr(self, "command_input", None):
            if event.type() == QEvent.Type.FocusIn:
                self.command_dock.setProperty("focused", True)
                self.command_dock.style().unpolish(self.command_dock)
                self.command_dock.style().polish(self.command_dock)
            elif event.type() == QEvent.Type.FocusOut:
                self.command_dock.setProperty("focused", False)
                self.command_dock.style().unpolish(self.command_dock)
                self.command_dock.style().polish(self.command_dock)
        return super().eventFilter(watched, event)

    # --------------------------------------------------------------- rename
    def _set_busy(self, busy: bool, message: str = "") -> None:
        self._busy = busy
        self.progress.setVisible(busy)
        for widget in (self.add_button, self.cbz_button, self.backup_button, self.undo_button,
                       self.clear_button, self.theme_button, self.select_all_button,
                       self.clear_selection_button, self.rules_button):
            widget.setEnabled(not busy)
        self.rename_button.setEnabled(not busy and self._ready_count() > 0 and self._conflict_count() == 0)
        self._update_undo_button()
        if message:
            self.status_label.setText(message)

    def _start_rename(self) -> None:
        if self._busy:
            return
        self._refresh_plan()
        conflicts = self._conflict_count()
        if conflicts:
            QMessageBox.warning(self, "Есть конфликты", f"Найдено проблем: {conflicts}. Исправь красные строки до запуска.")
            return
        pairs = [RenamePair(item.old_path, item.new_path)
                 for item in self.plan if item.status == "Готово" and item.changes_name]
        if not pairs:
            QMessageBox.information(self, "Нет изменений", "Для выбранных файлов новые имена совпадают с текущими.")
            return
        examples = "\n".join(f"{pair.source.name}  →  {pair.target.name}" for pair in pairs[:7])
        if len(pairs) > 7:
            examples += f"\n… и ещё {len(pairs) - 7} файлов"
        backup_text = "Проверенная резервная копия будет создана до изменений." if self.backup_check.isChecked() else "Автоматическая резервная копия отключена."
        answer = QMessageBox.question(
            self,
            "Подтвердить переименование",
            f"Будет переименовано: {len(pairs)} файлов.\n\n{examples}\n\n"
            f"{backup_text}\nСодержимое файлов не меняется, существующие имена не перезаписываются.\n\nПродолжить?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        self._set_busy(True, "Создаю резервную копию и переименовываю файлы…")
        self.rename_worker = RenameWorker(self.folder, pairs, self.backup_check.isChecked(), self.journal)
        self.rename_worker.result_ready.connect(self._rename_completed)
        self.rename_worker.error.connect(self._rename_failed)
        self.rename_worker.finished.connect(self._rename_thread_finished)
        self.rename_worker.start()

    def _rename_thread_finished(self) -> None:
        self.rename_worker = None
        self._set_busy(False)
        if self._scan_after_rename:
            self._scan_after_rename = False
            self._start_scan()

    def _rename_completed(self, executed: list[RenamePair], backup_path: str) -> None:
        undo_text = "Последнюю операцию можно отменить."
        self._update_undo_button()
        backup_text = f" Проверенная копия: {backup_path}" if backup_path else " Резервная копия отключена."
        self.status_label.setText(f"Готово: изменено имён — {len(executed)}. {undo_text}{backup_text}")
        self._scan_after_rename = True

    def _rename_failed(self, error: str) -> None:
        self.status_label.setText("Переименование остановлено. Проверь сообщение об ошибке.")
        QMessageBox.critical(self, "Переименование не выполнено", error)
        self._update_undo_button()

    def _update_undo_button(self) -> None:
        record = self.journal.last()
        self.undo_button.setEnabled(not self._busy and record is not None)
        if record:
            self.undo_button.setToolTip("Последняя операция: " + self.journal.undo_description())
        else:
            self.undo_button.setToolTip("История отмены пока пуста")

    def _start_undo(self) -> None:
        record = self.journal.last()
        if not record or self._busy:
            return
        count = int(record.get("count", 0))
        answer = QMessageBox.question(
            self, "Отменить последнюю операцию",
            f"Вернуть исходные имена для {count} файлов?\n\n"
            "Отмена возможна, если текущие файлы на месте и исходные имена свободны. Ничего не перезаписывается.\n\nПродолжить?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        self._set_busy(True, "Возвращаю исходные имена…")
        self.undo_worker = UndoWorker(self.journal)
        self.undo_worker.result_ready.connect(self._undo_completed)
        self.undo_worker.error.connect(self._undo_failed)
        self.undo_worker.finished.connect(self._undo_thread_finished)
        self.undo_worker.start()

    def _undo_thread_finished(self) -> None:
        self.undo_worker = None
        self._set_busy(False)
        if self._scan_after_undo:
            self._scan_after_undo = False
            if self.folder:
                self._start_scan()

    def _undo_completed(self, executed: list[RenamePair]) -> None:
        self._update_undo_button()
        self.status_label.setText(f"Отмена выполнена: восстановлены имена {len(executed)} файлов. Резервные копии сохранены.")
        self._scan_after_undo = bool(self.folder)

    def _undo_failed(self, error: str) -> None:
        self.status_label.setText("Отмена не выполнена. Существующие файлы не перезаписаны.")
        QMessageBox.warning(self, "Не удалось отменить", error)
        self._update_undo_button()

    # ------------------------------------------------------------------ CBZ
    def _start_cbz(self) -> None:
        if not self.folder or self._busy:
            if not self.folder:
                QMessageBox.information(self, "Папка не выбрана", "Сначала выбери папку с изображениями.")
            return
        output, _ = QFileDialog.getSaveFileName(
            self, "Сохранить CBZ", str(Path(self.folder) / (Path(self.folder).name + ".cbz")),
            "Comic Book ZIP (*.cbz)",
        )
        if not output:
            return
        if not output.casefold().endswith(".cbz"):
            output += ".cbz"
        overwrite = False
        if Path(output).exists():
            answer = QMessageBox.question(
                self, "Архив уже существует", f"Заменить существующий архив?\n\n{output}\n\nИсходные изображения не затрагиваются.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
            overwrite = True
        self._set_busy(True, "Собираю CBZ и проверяю CRC архива…")
        self.cbz_worker = CBZWorker(self.folder, output, self.recursive_check.isChecked(), overwrite)
        self.cbz_worker.result_ready.connect(self._cbz_completed)
        self.cbz_worker.error.connect(self._cbz_failed)
        self.cbz_worker.finished.connect(self._cbz_thread_finished)
        self.cbz_worker.start()

    def _cbz_thread_finished(self) -> None:
        self.cbz_worker = None
        self._set_busy(False)

    def _cbz_completed(self, result: CBZBuildResult) -> None:
        message = (f"CBZ собран и проверен.\n\nСтраниц: {result.image_count}\n"
                   f"Размер исходных изображений: {result.total_bytes / (1024 * 1024):.1f} MiB\n"
                   f"Файл: {result.output_path}")
        if result.missing_pages:
            preview = ", ".join(map(str, result.missing_pages[:24]))
            if len(result.missing_pages) > 24:
                preview += f" … и ещё {len(result.missing_pages) - 24}"
            message += f"\n\nВозможные пропуски номеров страниц: {preview}"
        else:
            message += "\n\nПропусков в найденной числовой последовательности не обнаружено."
        self.status_label.setText(message.replace("\n", " · "))
        QMessageBox.information(self, "CBZ готов", message)

    def _cbz_failed(self, error: str) -> None:
        self.status_label.setText("Сборка CBZ не завершена.")
        QMessageBox.critical(self, "Ошибка сборки CBZ", error)

    def _open_backups(self) -> None:
        if not self.folder:
            QMessageBox.information(self, "Нет папки", "Сначала выбери папку для просмотра резервных копий.")
            return
        backup_dir = Path(self.folder) / ".manga_renamer_backups"
        backup_dir.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(backup_dir)))

    # ------------------------------------------------------------ drag / drop
    def dragEnterEvent(self, event):  # noqa: N802 - Qt naming convention
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event):  # noqa: N802 - Qt naming convention
        paths = [Path(url.toLocalFile()).resolve() for url in event.mimeData().urls() if url.isLocalFile()]
        if not paths:
            event.ignore()
            return
        directories = [path for path in paths if path.is_dir()]
        files = [path for path in paths if path.is_file()]
        if len(paths) == 1 and directories:
            self.folder = str(directories[0])
            self.pending_selection = None
        elif files and len({str(path.parent) for path in files}) == 1 and not directories:
            self.folder = str(files[0].parent)
            self.pending_selection = {str(path) for path in files}
        else:
            QMessageBox.warning(self, "Неоднозначный набор", "Перетащи одну папку или файлы из одной папки. Смешанные каталоги не объединяются.")
            event.ignore()
            return
        self.folder_label.setText(self.folder)
        self._save_settings()
        self._start_scan()
        event.acceptProposedAction()

    # ------------------------------------------------------------------ close
    def closeEvent(self, event) -> None:  # noqa: N802 - Qt naming convention
        workers = (self.scan_worker, self.rename_worker, self.undo_worker, self.cbz_worker)
        if any(worker is not None and worker.isRunning() for worker in workers):
            QMessageBox.information(
                self, "Операция ещё выполняется",
                "Сначала дождись окончания сканирования, переименования или сборки CBZ. Закрытие во время операции небезопасно.",
            )
            event.ignore()
            return
        self._save_settings()
        super().closeEvent(event)


def main() -> int:
    app = QApplication(sys.argv)
    # Keep the internal identity for AppLocalDataLocation/Undo-history compatibility.
    app.setApplicationName("MangaRenamer")
    app.setOrganizationName("MangaTools")
    app.setApplicationDisplayName("FilePilot")
    app.setFont(QFont("Segoe UI Variable", 10))
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
