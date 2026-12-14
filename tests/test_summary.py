import sqlite3
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from notatnik import NoteRepository


class SummaryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'notes.db'
        self.repo = NoteRepository(self.path)
        self.note_id = self.repo.add('Tytuł', 'Treść')
        self.date = datetime.now(timezone.utc).isoformat()

    def save(self, text='Wynik'):
        self.repo.save_summary(self.note_id, text, 'qwen3:0.6b', self.date, 'Treść')

    def test_persistence_update_and_cascade(self):
        self.save()
        self.save('Poprawiony wynik')
        reopened = NoteRepository(self.path)
        self.assertEqual(reopened.get_summary(self.note_id)['summary'], 'Poprawiony wynik')
        self.assertEqual(reopened.get_summary(self.note_id)['model'], 'qwen3:0.6b')
        self.assertEqual(reopened.get(self.note_id).content, 'Treść')
        reopened.delete(self.note_id)
        self.assertIsNone(reopened.get_summary(self.note_id))

    def test_stale_and_deleted_results_cannot_be_saved(self):
        self.save()
        self.repo.update(self.note_id, 'Tytuł', 'Inna treść')
        with self.assertRaises(ValueError): self.save('Nieaktualne')
        self.assertEqual(self.repo.get_summary(self.note_id)['summary'], 'Wynik')
        self.repo.delete(self.note_id)
        with self.assertRaises(ValueError): self.save()

    def test_invalid_summary(self):
        for text in [' ', 'x'*10001]:
            with self.assertRaises(ValueError): self.save(text)
        self.assertIsNone(self.repo.get_summary(self.note_id))

    def test_migration_of_lab11_database(self):
        old = Path(self.temp.name) / 'old.db'
        with sqlite3.connect(old) as conn:
            conn.execute('CREATE TABLE notes (id INTEGER PRIMARY KEY, title TEXT NOT NULL, content TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL)')
            conn.execute("INSERT INTO notes VALUES (1, 'Stara', 'Treść', '2026-01-01', '2026-01-01')")
        conn.close()
        migrated = NoteRepository(old)
        self.assertEqual(migrated.get(1).title, 'Stara')
        migrated.save_summary(1, 'Wynik', 'model', self.date, 'Treść')
        migrated.initialize()
        self.assertEqual(migrated.get_summary(1)['summary'], 'Wynik')

    def test_reused_id_cannot_receive_old_result(self):
        old = self.repo.get(self.note_id)
        self.repo.delete(self.note_id)
        reused = self.repo.add('Tytuł', 'Treść')
        self.assertEqual(reused, self.note_id)
        with self.assertRaises(ValueError):
            self.repo.save_summary(reused, 'Wynik', 'model', self.date, 'Treść', expected_created_at=old.created_at)
