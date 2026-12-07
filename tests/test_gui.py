"""Test przepływu prawdziwych widżetów Tk na tymczasowej bazie."""
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from notatnik import NoteRepository
from notatnik.gui import NoteApp


class GuiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo = NoteRepository(Path(self.temp.name) / "notes.db")
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.app = NoteApp(self.root, self.repo)
        self.root.update()

    def fill(self, title, content):
        self.app.title.set(title)
        self.app.content.delete("1.0", "end")
        self.app.content.insert("1.0", content)

    @patch("notatnik.gui.messagebox.showerror")
    @patch("notatnik.gui.messagebox.askyesno")
    def test_crud_search_cancel_and_restart(self, confirm, error):
        app = self.app
        self.fill("", "Treść")
        app.save()
        error.assert_called_once()
        self.assertEqual(self.repo.list_notes(), [])
        self.fill("Zażółć O'Brien", "SQLite i Python")
        app.save()
        note_id = app.note_id
        self.root.update()
        self.assertEqual(len(app.tree.get_children()), 1)
        self.fill("Nowy plan", "Zmieniona treść")
        app.save()
        self.assertEqual(self.repo.get(note_id).title, "Nowy plan")
        app.query.set("brak wyniku")
        app.search()
        self.assertEqual(app.tree.get_children(), ())
        app.query.set("TREŚĆ")
        app.search()
        self.assertEqual(len(app.tree.get_children()), 1)
        self.fill("Niezapisane", "Zmiany")
        confirm.return_value = False
        app.new()
        self.assertEqual(app.title.get(), "Niezapisane")
        app.delete()
        self.assertIsNotNone(self.repo.get(note_id))
        confirm.return_value = True
        app.cancel()
        self.assertEqual(app.title.get(), "Nowy plan")
        reopened = NoteRepository(self.repo.db_path)
        self.assertEqual(reopened.get(note_id).content, "Zmieniona treść")
        app.delete()
        self.assertIsNone(reopened.get(note_id))
        self.assertIsNone(app.note_id)
        self.assertEqual(app.tree.get_children(), ())

    @patch("notatnik.gui.messagebox.askyesno", return_value=False)
    def test_switch_preserves_unsaved_changes(self, confirm):
        first = self.repo.add("Pierwsza", "Treść A")
        second = self.repo.add("Druga", "Treść B")
        self.app.refresh()
        self.app.load(self.repo.get(first))
        self.fill("Zmiany", "Nie zapisuj")
        self.app.tree.selection_set(str(second))
        self.app.select()
        self.root.update()
        self.assertEqual(self.app.note_id, first)
        self.assertEqual(self.app.title.get(), "Zmiany")
        self.assertEqual(self.app.tree.selection(), (str(first),))


if __name__ == "__main__":
    unittest.main()
