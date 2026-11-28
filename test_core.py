import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import renamer_core

from renamer_core import (
    JournalStore,
    RenamePair,
    build_plan,
    execute_rename_pairs,
    scan_files,
)


class RenamerCoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def make_file(self, name: str, content: bytes = b"sample") -> Path:
        path = self.root / name
        path.write_bytes(content)
        return path

    def test_scan_is_non_recursive_by_default_and_finds_digits_in_stem(self):
        self.make_file("page10.jpg")
        self.make_file("cover.jpg")
        (self.root / "sub").mkdir()
        (self.root / "sub" / "page2.jpg").write_bytes(b"sub")

        entries, errors = scan_files(self.root, recursive=False)
        self.assertEqual(errors, 0)
        self.assertEqual([entry.path.name for entry in entries], ["page10.jpg"])

        entries_recursive, _ = scan_files(self.root, recursive=True)
        self.assertEqual(len(entries_recursive), 2)

    def test_zero_padding_and_range_offset(self):
        self.make_file("page7.jpg")
        self.make_file("page10.jpg")
        self.make_file("Chapter 32.cbz")
        entries, _ = scan_files(self.root)
        selected = {str(entry.path) for entry in entries}

        padded = build_plan(entries, selected, {"mode": "pad", "width": 3})
        names = {item.entry.path.name: item.new_name for item in padded}
        self.assertEqual(names["page7.jpg"], "page007.jpg")
        self.assertEqual(names["page10.jpg"], "page010.jpg")

        shifted = build_plan(entries, selected, {
            "mode": "offset", "range_enabled": True, "range_min": 32,
            "range_max": 84, "offset": -5, "preserve_width": True,
        })
        chapter = next(item for item in shifted if item.entry.path.name == "Chapter 32.cbz")
        page = next(item for item in shifted if item.entry.path.name == "page7.jpg")
        self.assertEqual(chapter.new_name, "Chapter 27.cbz")
        self.assertEqual(page.status, "Вне диапазона")

    def test_progressive_and_sequential_numbering_use_natural_order(self):
        self.make_file("page1.jpg")
        self.make_file("page2.jpg")
        self.make_file("page10.jpg")
        entries, _ = scan_files(self.root)
        selected = {str(entry.path) for entry in entries}

        progressive = build_plan(entries, selected, {
            "mode": "progressive", "progressive_start": 1,
            "progressive_step": 1, "preserve_width": True,
        })
        self.assertEqual([item.new_name for item in progressive], ["page2.jpg", "page4.jpg", "page13.jpg"])

        sequential = build_plan(entries, selected, {
            "mode": "sequence", "sequence_start": 10, "sequence_step": 2,
            "preserve_width": False, "width": 3,
        })
        self.assertEqual([item.new_name for item in sequential], ["page010.jpg", "page012.jpg", "page014.jpg"])

    def test_custom_template(self):
        self.make_file("Chapter 8 - raw.cbz")
        entries, _ = scan_files(self.root)
        plan = build_plan(entries, {str(entries[0].path)}, {
            "mode": "template", "template": "{prefix}CH-{number:03d}{suffix}{ext}",
        })
        self.assertEqual(plan[0].new_name, "Chapter CH-008 - raw.cbz")

    def test_existing_target_and_dependent_chain_are_blocked(self):
        p1 = self.make_file("p1.jpg", b"one")
        p2 = self.make_file("p2.jpg", b"two")
        self.make_file("p3.jpg", b"three")
        entries, _ = scan_files(self.root)
        by_name = {entry.path.name: entry for entry in entries}
        plan = build_plan([by_name["p1.jpg"], by_name["p2.jpg"]], {str(p1), str(p2)}, {
            "mode": "offset", "offset": 1, "preserve_width": True,
        })
        self.assertEqual([item.status for item in plan], ["Конфликт", "Конфликт"])
        self.assertEqual(p1.read_bytes(), b"one")
        self.assertEqual(p2.read_bytes(), b"two")

    def test_os_error_during_commit_rolls_the_whole_batch_back(self):
        first = self.make_file("a1.jpg", b"first")
        second = self.make_file("a2.jpg", b"second")
        pairs = [
            RenamePair(first, self.root / "a2.jpg"),
            RenamePair(second, self.root / "a3.jpg"),
        ]
        real_rename = renamer_core.os.rename

        def fail_on_second_final_name(source, target):
            if Path(target).name == "a3.jpg":
                raise OSError("simulated finalization failure")
            return real_rename(source, target)

        with patch("renamer_core.os.rename", side_effect=fail_on_second_final_name):
            with self.assertRaisesRegex(RuntimeError, "Исходные имена восстановлены"):
                execute_rename_pairs(pairs)

        self.assertEqual(first.read_bytes(), b"first")
        self.assertEqual(second.read_bytes(), b"second")
        self.assertFalse((self.root / "a3.jpg").exists())

    def test_two_phase_rename_and_journal_undo_preserve_contents(self):
        first = self.make_file("page1.jpg", b"first")
        second = self.make_file("page2.jpg", b"second")
        pairs = [RenamePair(first, self.root / "page2.jpg"), RenamePair(second, self.root / "page3.jpg")]

        executed = execute_rename_pairs(pairs)
        self.assertEqual(len(executed), 2)
        self.assertEqual((self.root / "page2.jpg").read_bytes(), b"first")
        self.assertEqual((self.root / "page3.jpg").read_bytes(), b"second")

        journal = JournalStore(self.root / "appdata" / "history.json")
        journal.record(executed)
        journal.undo_last()
        self.assertEqual(first.read_bytes(), b"first")
        self.assertEqual(second.read_bytes(), b"second")
        self.assertIsNone(journal.last())


    def test_interrupted_staging_transaction_is_rolled_back_on_next_launch(self):
        first = self.make_file("page1.jpg", b"first")
        second = self.make_file("page2.jpg", b"second")
        pairs = [RenamePair(first, self.root / "page2.jpg"), RenamePair(second, self.root / "page3.jpg")]
        history_path = self.root / "appdata" / "history.json"
        pending_path = history_path.with_name("pending_transaction.json")
        real_rename = renamer_core.os.rename
        calls = 0

        def simulate_process_exit(source, target):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise SystemExit("simulated hard process exit during staging")
            return real_rename(source, target)

        with patch("renamer_core.os.rename", side_effect=simulate_process_exit):
            with self.assertRaises(SystemExit):
                execute_rename_pairs(
                    pairs,
                    transaction_manifest_path=pending_path,
                    transaction_id="stage-crash",
                    transaction_metadata={"operation": "rename"},
                )

        journal = JournalStore(history_path)
        message = journal.recover_pending_transaction()
        self.assertIn("восстановлены", message)
        self.assertEqual(first.read_bytes(), b"first")
        self.assertEqual(second.read_bytes(), b"second")
        self.assertFalse(pending_path.exists())
        self.assertIsNone(journal.last())

    def test_interrupted_finalizing_transaction_is_rolled_back_on_next_launch(self):
        first = self.make_file("page1.jpg", b"first")
        second = self.make_file("page2.jpg", b"second")
        pairs = [RenamePair(first, self.root / "page2.jpg"), RenamePair(second, self.root / "page3.jpg")]
        history_path = self.root / "appdata" / "history.json"
        pending_path = history_path.with_name("pending_transaction.json")
        real_rename = renamer_core.os.rename
        calls = 0

        def simulate_process_exit(source, target):
            nonlocal calls
            calls += 1
            if calls == 4:
                raise SystemExit("simulated hard process exit during finalization")
            return real_rename(source, target)

        with patch("renamer_core.os.rename", side_effect=simulate_process_exit):
            with self.assertRaises(SystemExit):
                execute_rename_pairs(
                    pairs,
                    transaction_manifest_path=pending_path,
                    transaction_id="final-crash",
                    transaction_metadata={"operation": "rename"},
                )

        journal = JournalStore(history_path)
        message = journal.recover_pending_transaction()
        self.assertIn("восстановлены", message)
        self.assertEqual(first.read_bytes(), b"first")
        self.assertEqual(second.read_bytes(), b"second")
        self.assertFalse(pending_path.exists())
        self.assertIsNone(journal.last())

    def test_recovery_can_resume_if_recovery_itself_is_interrupted(self):
        first = self.make_file("page1.jpg", b"first")
        second = self.make_file("page2.jpg", b"second")
        pairs = [RenamePair(first, self.root / "page2.jpg"), RenamePair(second, self.root / "page3.jpg")]
        history_path = self.root / "appdata" / "history.json"
        pending_path = history_path.with_name("pending_transaction.json")
        real_rename = renamer_core.os.rename
        calls = 0

        def interrupt_finalization(source, target):
            nonlocal calls
            calls += 1
            if calls == 4:
                raise SystemExit("simulated process exit during rename finalization")
            return real_rename(source, target)

        with patch("renamer_core.os.rename", side_effect=interrupt_finalization):
            with self.assertRaises(SystemExit):
                execute_rename_pairs(
                    pairs,
                    transaction_manifest_path=pending_path,
                    transaction_id="recovery-restart",
                    transaction_metadata={"operation": "rename"},
                )

        journal = JournalStore(history_path)
        recovery_calls = 0

        def interrupt_recovery(source, target):
            nonlocal recovery_calls
            recovery_calls += 1
            if recovery_calls == 4:
                raise SystemExit("simulated process exit during recovery restore")
            return real_rename(source, target)

        with patch("renamer_core.os.rename", side_effect=interrupt_recovery):
            with self.assertRaises(SystemExit):
                journal.recover_pending_transaction()

        # A second launch must resume the recovery without confusing restored
        # source names with destinations in a swap/rename chain.
        message = journal.recover_pending_transaction()
        self.assertIn("восстановлены", message)
        self.assertEqual(first.read_bytes(), b"first")
        self.assertEqual(second.read_bytes(), b"second")
        self.assertFalse(pending_path.exists())

    def test_completed_transaction_is_reconciled_into_undo_history(self):
        original = self.make_file("page1.jpg", b"page contents")
        target = self.root / "page2.jpg"
        history_path = self.root / "appdata" / "history.json"
        pending_path = history_path.with_name("pending_transaction.json")
        pairs = [RenamePair(original, target)]

        execute_rename_pairs(
            pairs,
            transaction_manifest_path=pending_path,
            transaction_id="completed-before-history",
            transaction_metadata={"operation": "rename"},
        )
        self.assertTrue(target.exists())
        self.assertFalse(history_path.exists())

        journal = JournalStore(history_path)
        message = journal.recover_pending_transaction()
        self.assertIn("историю Undo", message)
        self.assertEqual(journal.last()["id"], "completed-before-history")
        self.assertFalse(pending_path.exists())
        journal.undo_last()
        self.assertEqual(original.read_bytes(), b"page contents")



class FilePilotFeatureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def make_file(self, name: str, content: bytes = b"page") -> Path:
        path = self.root / name
        path.write_bytes(content)
        return path

    def test_year_month_suffix_is_not_misread_as_page_version(self):
        self.make_file("scan_2024_11.jpg")
        entries, _ = scan_files(self.root)
        entry = entries[0]
        self.assertIsNone(entry.version_span)
        plan = build_plan(entries, {str(entry.path)}, {"mode": "offset", "offset": 1, "token_mode": "page"})
        self.assertEqual(plan[0].new_name, "scan_2024_12.jpg")

    def test_trailing_version_is_not_selected_as_page_number(self):
        self.make_file("page_97_2.jpg")
        entries, _ = scan_files(self.root)
        plan = build_plan(entries, {str(entries[0].path)}, {
            "mode": "offset", "offset": 1, "token_mode": "page", "preserve_width": True,
        })
        self.assertEqual(plan[0].new_name, "page_98_2.jpg")

    def test_sequence_keeps_page_variants_on_the_same_logical_page(self):
        self.make_file("page_97.jpg")
        self.make_file("page_97_2.jpg")
        self.make_file("page_98.jpg")
        entries, _ = scan_files(self.root)
        plan = build_plan(entries, {str(entry.path) for entry in entries}, {
            "mode": "sequence", "sequence_start": 1, "sequence_step": 1,
            "width": 3, "preserve_width": False, "token_mode": "page",
            "version_policy": "keep",
        })
        names = {item.entry.path.name: item.new_name for item in plan}
        self.assertEqual(names["page_97.jpg"], "page_001.jpg")
        self.assertEqual(names["page_97_2.jpg"], "page_001_2.jpg")
        self.assertEqual(names["page_98.jpg"], "page_002.jpg")

    def test_single_version_can_collapse_but_multiple_versions_are_preserved(self):
        self.make_file("solo_97_2.jpg")
        entries, _ = scan_files(self.root)
        single = build_plan(entries, {str(entry.path) for entry in entries}, {
            "mode": "pad", "width": 3, "version_policy": "collapse_single", "token_mode": "page",
        })
        self.assertEqual(single[0].new_name, "solo_097.jpg")

        self.make_file("group_97_2.jpg")
        self.make_file("group_97_3.jpg")
        entries, _ = scan_files(self.root)
        group = [entry for entry in entries if entry.stem.startswith("group_")]
        grouped = build_plan(group, {str(entry.path) for entry in group}, {
            "mode": "pad", "width": 3, "version_policy": "collapse_single", "token_mode": "page",
        })
        names = {item.entry.path.name: item.new_name for item in grouped}
        self.assertEqual(names["group_97_2.jpg"], "group_097_2.jpg")
        self.assertEqual(names["group_97_3.jpg"], "group_097_3.jpg")

    def test_backup_is_published_only_after_all_files_are_copied_and_verified(self):
        from renamer_core import create_verified_backup

        first = self.make_file("001.jpg", b"one")
        second = self.make_file("002.jpg", b"two")
        pairs = [
            RenamePair(first, self.root / "011.jpg"),
            RenamePair(second, self.root / "012.jpg"),
        ]
        real_copy2 = renamer_core.shutil.copy2
        calls = 0

        def interrupt_copy(source, target, *args, **kwargs):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise SystemExit("simulated power loss while backing up")
            return real_copy2(source, target, *args, **kwargs)

        with patch("renamer_core.shutil.copy2", side_effect=interrupt_copy):
            with self.assertRaises(SystemExit):
                create_verified_backup(self.root, pairs)

        backup_root = self.root / ".manga_renamer_backups"
        self.assertTrue(backup_root.is_dir())
        self.assertEqual(list(backup_root.glob("20*_*")), [])
        incomplete = list(backup_root.glob(".*.incomplete"))
        self.assertEqual(len(incomplete), 1)
        self.assertFalse((incomplete[0] / "manifest.json").exists())

    def test_verified_backup_and_safe_restore(self):
        from renamer_core import create_verified_backup, restore_backup_snapshot, verify_backup_snapshot

        original = self.make_file("page_001.jpg", b"original-page-bytes")
        pairs = [RenamePair(original, self.root / "page_002.jpg")]
        backup = create_verified_backup(self.root, pairs)
        valid, message = verify_backup_snapshot(backup.path)
        self.assertTrue(valid, message)
        self.assertEqual(backup.file_count, 1)

        original.unlink()
        restored, skipped = restore_backup_snapshot(backup.path)
        self.assertEqual(restored, 1)
        self.assertEqual(skipped, [])
        self.assertEqual(original.read_bytes(), b"original-page-bytes")

        original.write_bytes(b"new-file-must-not-be-overwritten")
        restored, skipped = restore_backup_snapshot(backup.path)
        self.assertEqual(restored, 0)
        self.assertEqual(skipped, ["page_001.jpg"])
        self.assertEqual(original.read_bytes(), b"new-file-must-not-be-overwritten")

    def test_recursive_scan_ignores_backup_folder(self):
        self.make_file("page_1.jpg")
        backup_folder = self.root / ".manga_renamer_backups" / "snapshot_20261113"
        backup_folder.mkdir(parents=True)
        (backup_folder / "page_2.jpg").write_bytes(b"backup")
        entries, _ = scan_files(self.root, recursive=True)
        self.assertEqual([entry.relative_path for entry in entries], ["page_1.jpg"])

    def test_cbz_contains_every_image_and_is_crc_verified(self):
        import zipfile
        from renamer_core import build_cbz

        self.make_file("001.jpg", b"page one")
        self.make_file("002.jpg", b"page two")
        self.make_file("004.jpg", b"page four")
        self.make_file("cover.png", b"cover without digits")
        output = self.root / "volume.cbz"
        result = build_cbz(self.root, output)
        self.assertTrue(result.verified)
        self.assertEqual(result.image_count, 4)
        self.assertEqual(result.missing_pages, (3,))
        with zipfile.ZipFile(output, "r") as archive:
            self.assertIsNone(archive.testzip())
            names = archive.namelist()
            self.assertEqual(len(names), len(set(names)))
            self.assertTrue(names[0].startswith("000001_001.jpg"))
            self.assertEqual(archive.read(names[0]), b"page one")

    def test_cbz_never_overwrites_without_explicit_permission(self):
        from renamer_core import build_cbz

        self.make_file("1.jpg", b"page")
        output = self.root / "existing.cbz"
        output.write_bytes(b"existing data")
        with self.assertRaises(FileExistsError):
            build_cbz(self.root, output)
        self.assertEqual(output.read_bytes(), b"existing data")

    def test_undo_refuses_to_overwrite_recreated_original_name(self):
        original = self.make_file("page_1.jpg", b"original")
        moved = self.root / "page_2.jpg"
        executed = execute_rename_pairs([RenamePair(original, moved)])
        journal = JournalStore(self.root / "appdata" / "history.json")
        journal.record(executed)
        original.write_bytes(b"new unrelated file")
        with self.assertRaises(FileExistsError):
            journal.undo_last()
        self.assertEqual(original.read_bytes(), b"new unrelated file")
        self.assertEqual(moved.read_bytes(), b"original")


    def test_verified_backup_rename_and_undo_round_trip(self):
        from renamer_core import create_verified_backup, verify_backup_snapshot

        first = self.make_file("001.jpg", b"page-one-original")
        second = self.make_file("002.jpg", b"page-two-original")
        entries, _ = scan_files(self.root)
        plan = build_plan(entries, {str(entry.path) for entry in entries}, {
            "mode": "offset", "offset": 1, "preserve_width": True, "token_mode": "page",
        })
        self.assertTrue(all(item.status == "Готово" for item in plan))
        pairs = [RenamePair(item.old_path, item.new_path) for item in plan]
        backup = create_verified_backup(self.root, pairs)
        executed = execute_rename_pairs(pairs)
        journal = JournalStore(self.root / "appdata" / "history.json")
        journal.record(executed, backup_snapshot=str(backup.path))
        self.assertEqual((self.root / "002.jpg").read_bytes(), b"page-one-original")
        self.assertEqual((self.root / "003.jpg").read_bytes(), b"page-two-original")
        journal.undo_last()
        self.assertEqual(first.read_bytes(), b"page-one-original")
        self.assertEqual(second.read_bytes(), b"page-two-original")
        valid, message = verify_backup_snapshot(backup.path)
        self.assertTrue(valid, message)


if __name__ == "__main__":
    unittest.main(verbosity=2)
