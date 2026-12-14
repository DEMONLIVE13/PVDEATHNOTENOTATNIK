import tempfile
import threading
import time
import tkinter as tk
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
from notatnik import NoteRepository
from notatnik.gui import NoteApp
from notatnik.config import AIConfig
from notatnik.assistant import AIError


class AIGuiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo = NoteRepository(Path(self.temp.name) / 'notes.db')
        self.note_id = self.repo.add('Tytuł', 'Treść')
        self.root = tk.Tk()
        self.root.withdraw()
        def cleanup():
            if self.app.ai.timer is not None:
                self.root.after_cancel(self.app.ai.timer)
            self.root.destroy()
        self.addCleanup(cleanup)
        self.app = NoteApp(self.root, self.repo)
        self.app.load(self.repo.get(self.note_id))
        self.root.update()

    def pump(self, predicate):
        deadline = time.monotonic() + 2
        while not predicate() and time.monotonic() < deadline:
            self.root.update()
            time.sleep(.01)
        self.assertTrue(predicate())

    @patch('notatnik.ai_gui.LocalNoteAssistant.summarize')
    def test_worker_does_not_block_crud_and_ignores_duplicate_start(self, summarize):
        release = threading.Event()
        self.addCleanup(release.set)
        summarize.side_effect = lambda text: (release.wait(1), 'Streszczenie')[1]
        ai = self.app.ai
        with patch.object(ai, 'editor') as editor:
            ai.start()
            self.assertIsNotNone(ai.active)
            self.assertIn('Przetwarzanie', ai.label.get())
            ai.start()
            other = self.repo.add('Druga', 'Inna treść')
            self.app.refresh()
            self.root.update()
            self.assertEqual(len(self.app.tree.get_children()), 2)
            self.app.load(self.repo.get(other))
            release.set()
            self.pump(lambda: ai.active is None)
            self.assertEqual(summarize.call_count, 1)
            self.assertEqual(editor.call_args.args[0], self.note_id)
            self.assertEqual(self.repo.get(other).content, 'Inna treść')
            self.assertEqual(str(ai.button['state']), 'normal')

    @patch('notatnik.ai_gui.messagebox.showerror')
    @patch('notatnik.ai_gui.LocalNoteAssistant.summarize', side_effect=AIError('Brak serwera'))
    def test_failure_leaves_note_and_crud_available(self, summarize, error):
        self.app.ai.start()
        self.pump(lambda: self.app.ai.active is None)
        error.assert_called_once()
        self.assertEqual(self.repo.get(self.note_id).content, 'Treść')
        self.app.title.set('Nowy tytuł')
        self.app.save()
        self.assertEqual(self.repo.get(self.note_id).title, 'Nowy tytuł')

    @patch('notatnik.ai_gui.messagebox.showerror')
    @patch('notatnik.ai_gui.AIConfig.load', return_value=AIConfig(timeout_seconds=.05))
    @patch('notatnik.ai_gui.LocalNoteAssistant.summarize')
    def test_total_timeout_and_late_result(self, summarize, config, error):
        release = threading.Event()
        self.addCleanup(release.set)
        summarize.side_effect = lambda text: (release.wait(1), 'Spóźniony wynik')[1]
        with patch.object(self.app.ai, 'editor') as editor:
            self.app.ai.start()
            self.pump(lambda: self.app.ai.active is None)
            release.set()
            self.app.ai.poll()
            editor.assert_not_called()
            error.assert_called_once()
            self.assertEqual(str(self.app.ai.button['state']), 'normal')

    @patch('notatnik.ai_gui.messagebox.showerror')
    def test_edit_save_reopen_and_stale_result(self, error):
        ai = self.app.ai
        root, text, save = ai.editor(self.note_id, 'Wygenerowany wynik', 'model', datetime.now(timezone.utc).isoformat(), 'Treść')
        self.assertIsNone(self.repo.get_summary(self.note_id))
        text.delete('1.0', 'end'); text.insert('1.0', 'Poprawiony wynik')
        save()
        self.assertEqual(NoteRepository(self.repo.db_path).get_summary(self.note_id)['summary'], 'Poprawiony wynik')
        self.assertEqual(self.repo.get(self.note_id).content, 'Treść')
        self.repo.update(self.note_id, 'Tytuł', 'Zmiana źródła')
        text.insert('end', ' więcej')
        save()
        error.assert_called_once()
        self.assertEqual(self.repo.get_summary(self.note_id)['summary'], 'Poprawiony wynik')

    @patch('notatnik.ai_gui.messagebox.showerror')
    def test_unsaved_note_cannot_start(self, error):
        self.app.title.set('Niezapisane zmiany')
        self.app.ai.start()
        error.assert_called_once()
        self.assertIsNone(self.app.ai.active)
