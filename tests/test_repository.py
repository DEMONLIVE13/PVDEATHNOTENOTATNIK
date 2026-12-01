import sqlite3
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from notatnik import NoteRepository


class RepositoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "nested" / "notes.db"
        self.repo = NoteRepository(self.path)

    def test_initialization_is_automatic_and_repeatable(self):
        self.assertTrue(self.path.exists())
        self.repo.initialize()
        self.assertEqual(self.repo.list_notes(), [])

    def test_create_and_read(self):
        note_id = self.repo.add("  Tytuł  ", "Treść")
        note = self.repo.get(note_id)
        self.assertEqual((note.title, note.content), ("Tytuł", "Treść"))
        self.assertEqual(note.created_at, note.updated_at)
        self.assertIsNotNone(datetime.fromisoformat(note.created_at).tzinfo)
        self.assertEqual(self.repo.list_notes(), [note])

    def test_update_preserves_creation_date(self):
        note_id = self.repo.add("A", "B")
        before = self.repo.get(note_id)
        self.assertTrue(self.repo.update(note_id, "C", "D"))
        after = self.repo.get(note_id)
        self.assertEqual((after.title, after.content), ("C", "D"))
        self.assertEqual(after.created_at, before.created_at)
        self.assertGreater(after.updated_at, before.updated_at)

    def test_delete_and_missing_ids(self):
        note_id = self.repo.add("A", "B")
        self.assertTrue(self.repo.delete(note_id))
        self.assertIsNone(self.repo.get(note_id))
        self.assertFalse(self.repo.delete(note_id))
        self.assertFalse(self.repo.update(note_id, "C", "D"))

    def test_restart_preserves_changes_and_deletion(self):
        first = self.repo.add("A", "B")
        second = self.repo.add("C", "D")
        self.repo.update(first, "E", "F")
        self.repo.delete(second)
        reopened = NoteRepository(self.path)
        self.assertEqual(reopened.get(first).content, "F")
        self.assertIsNone(reopened.get(second))

    def test_validation_does_not_change_data(self):
        note_id = self.repo.add("A", "B")
        before = self.repo.get(note_id)
        for title, content in [("", "B"), (" \n\t", "B"), ("A", ""), ("A", " \n")]:
            with self.subTest(title=title, content=content):
                with self.assertRaises(ValueError):
                    self.repo.add(title, content)
                with self.assertRaises(ValueError):
                    self.repo.update(note_id, title, content)
        self.assertEqual(self.repo.list_notes(), [before])

    def test_polish_apostrophes_and_sql_injection_are_data(self):
        payload = "O'Brien'); DROP TABLE notes; --"
        note_id = self.repo.add(payload, "Zażółć gęślą jaźń")
        self.assertEqual(self.repo.get(note_id).title, payload)
        self.assertEqual(self.repo.search("GĘŚLĄ")[0].id, note_id)
        self.assertEqual(self.repo.search("O'Brien")[0].id, note_id)
        self.assertEqual(self.repo.search("' OR 1=1 --"), [])
        self.repo.update(note_id, "Nowy", payload)
        self.assertEqual(self.repo.get(note_id).content, payload)

    def test_literal_search_and_order(self):
        first = self.repo.add("100%", "znak _")
        second = self.repo.add("Inna", "Treść")
        self.assertEqual([n.id for n in self.repo.search("%")], [first])
        self.assertEqual([n.id for n in self.repo.search("_")], [first])
        self.repo.update(first, "100%", "znak _")
        self.assertEqual([n.id for n in self.repo.list_notes()], [first, second])

    def test_transaction_rolls_back(self):
        with self.assertRaises(sqlite3.IntegrityError):
            with self.repo.connect() as connection:
                connection.execute("INSERT INTO notes VALUES (?, ?, ?, ?, ?)", (1, "A", "B", "date", "date"))
                connection.execute("INSERT INTO notes VALUES (?, ?, ?, ?, ?)", (2, "", "B", "date", "date"))
        self.assertEqual(self.repo.list_notes(), [])

    def test_database_rejects_empty_content(self):
        with self.assertRaises(sqlite3.IntegrityError):
            with self.repo.connect() as connection:
                connection.execute("INSERT INTO notes VALUES (?, ?, ?, ?, ?)", (1, "A", "", "date", "date"))


if __name__ == "__main__":
    unittest.main()
