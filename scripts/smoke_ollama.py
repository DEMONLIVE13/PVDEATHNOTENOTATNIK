"""Opcjonalny test prawdziwej Ollama; uruchom z katalogu projektu.
python -m scripts.smoke_ollama
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import tempfile
import time
import tkinter as tk
from notatnik import NoteRepository
from notatnik.gui import NoteApp


def main():
    report = {"tested_at": datetime.now(timezone.utc).isoformat(), "model": "qwen3:0.6b", "context_tokens": 4096, "cases": []}
    samples = [
        "Spotkanie projektowe odbędzie się w poniedziałek o 10.00. Szymon przygotuje testy. Do piątku trzeba ukończyć dokumentację.",
        "SQLite zapisuje notatki lokalnie. Ollama tworzy opcjonalne streszczenie. Brak serwera nie blokuje edycji.",
        "Notatka O'Briena: zażółć gęślą jaźń. Zadanie wykonano w 100%.",
    ]
    with tempfile.TemporaryDirectory() as folder:
        repo = NoteRepository(Path(folder) / 'smoke.db')
        root = tk.Tk()
        root.withdraw()
        app = NoteApp(root, repo)
        errors = []
        app.error = lambda error: errors.append(str(error))
        original_editor = app.ai.editor
        results = []
        def editor(*args, **kwargs):
            window, text, save = original_editor(*args, **kwargs)
            window.withdraw()
            generated = text.get('1.0', 'end-1c')
            text.insert('end', '\nSprawdzono wynik.')
            save()
            results.append(generated)
            app.ai.windows.discard(window)
            window.destroy()
        app.ai.editor = editor
        try:
            for i, sample in enumerate(samples, 1):
                note_id = repo.add(f'Próba {i}', sample)
                app.load(repo.get(note_id))
                before = len(results)
                start = time.monotonic()
                app.ai.start()
                # CRUD i zdarzenia Tk działają podczas prawdziwego żądania HTTP.
                transient = repo.add('CRUD podczas generowania', 'Dane kontrolne')
                repo.update(transient, 'Aktualizacja', 'CRUD nadal działa')
                repo.delete(transient)
                heartbeats = 0
                while app.ai.active is not None and time.monotonic() - start < 70:
                    root.update()
                    heartbeats += 1
                    time.sleep(.01)
                if errors or len(results) != before + 1:
                    raise RuntimeError('; '.join(errors) or 'Brak wyniku przed upływem limitu')
                stored = NoteRepository(repo.db_path).get_summary(note_id)
                assert stored['summary'] == results[-1] + '\nSprawdzono wynik.'
                assert repo.get(note_id).content == sample
                report['cases'].append({"input": sample, "output": results[-1], "seconds": round(time.monotonic() - start, 2), "gui_iterations": heartbeats, "edited_result_persisted": True, "source_unchanged": True})
                print(f'Próba {i}: OK ({report["cases"][-1]["seconds"]} s)', flush=True)
        finally:
            if app.ai.timer is not None:
                root.after_cancel(app.ai.timer)
            root.destroy()
    Path('docs/ollama-smoke.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
