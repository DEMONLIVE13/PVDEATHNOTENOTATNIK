"""Wątek HTTP komunikuje się z GUI wyłącznie przez kolejkę."""
from datetime import datetime, timezone
from queue import Queue, Empty
import sqlite3
import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox
from tkinter.scrolledtext import ScrolledText
from .assistant import LocalNoteAssistant, AIError
from .config import AIConfig


class AIController:
    def __init__(self, app):
        self.app = app
        self.active = None
        self.queue = Queue()
        self.timer = None
        self.windows = set()
        self.closed = False
        self.button = ttk.Button(app.ai_bar, text="Streść lokalnie (AI)", command=self.start)
        self.button.pack(side="left", padx=(0, 6))
        ttk.Button(app.ai_bar, text="Zapisane streszczenie", command=self.show_saved).pack(side="left")
        self.label = tk.StringVar(value="AI opcjonalne — dane pozostają na komputerze")
        ttk.Label(app.ai_bar, textvariable=self.label).pack(side="left", padx=8)

    def start(self):
        if self.active is not None:
            return
        app = self.app
        try:
            if app.note_id is None or app.values() != app.original:
                raise ValueError("Najpierw zapisz notatkę i jej zmiany.")
            note = app.repo.get(app.note_id)
            if note is None:
                raise ValueError("Notatka nie istnieje.")
            config = AIConfig.load()
        except (ValueError, OSError, sqlite3.Error) as error:
            app.error(error)
            return
        token = object()
        self.active = (token, note, config, time.monotonic())
        self.button.configure(state="disabled")
        self.label.set("Przetwarzanie… możesz nadal korzystać z notatnika")
        # Worker nie odczytuje ani nie zmienia widżetów Tk.
        queue = self.queue
        def worker():
            try:
                result = LocalNoteAssistant(config).summarize(note.content)
                queue.put((token, result, datetime.now(timezone.utc).isoformat(), None))
            except AIError as error:
                queue.put((token, None, None, str(error)))
            except Exception:
                queue.put((token, None, None, "Nieoczekiwany błąd AI. Notatka pozostała bez zmian."))
        threading.Thread(target=worker, daemon=True).start()
        self.timer = app.root.after(50, self.poll)

    def finish(self, text):
        self.active = None
        self.timer = None
        self.button.configure(state="normal")
        self.label.set(text)

    def poll(self):
        self.timer = None
        if self.closed or self.active is None:
            return
        token, note, config, started = self.active
        # Całkowity limit czasu niezależny od etapowych timeoutów socketu.
        if time.monotonic() - started >= config.timeout_seconds:
            self.finish("Przekroczono czas oczekiwania. CRUD nadal działa.")
            self.app.error("Przekroczono czas oczekiwania na Ollama. Spróbuj ponownie lub zmień timeout_seconds w config.json.")
            return
        while True:
            try:
                result_token, result, generated_at, error = self.queue.get_nowait()
            except Empty:
                break
            if result_token is not token:
                continue
            self.finish("Błąd AI — notatka bez zmian" if error else "Wynik gotowy — sprawdź i zapisz")
            if error:
                self.app.error(error)
            else:
                try:
                    self.editor(note.id, result, config.model, generated_at, note.content, source_created_at=note.created_at)
                except (ValueError, sqlite3.Error, OSError) as exc:
                    self.app.error(exc)
            return
        self.timer = self.app.root.after(50, self.poll)

    def show_saved(self):
        app = self.app
        if app.note_id is None:
            app.error("Wybierz zapisaną notatkę.")
            return
        try:
            saved = app.repo.get_summary(app.note_id)
            if not saved:
                app.error("Ta notatka nie ma zapisanego streszczenia.")
                return
            self.editor(app.note_id, saved['summary'], saved['model'], saved['generated_at'], saved['source_content'], saved=True)
        except (ValueError, OSError, sqlite3.Error) as error:
            app.error(error)

    def editor(self, note_id, summary, model, generated_at, source_content, saved=False, source_created_at=None):
        root = tk.Toplevel(self.app.root)
        self.windows.add(root)
        root.title(f"Wynik AI — notatka #{note_id}")
        root.geometry("650x460")
        root.minsize(480, 320)
        frame = ttk.Frame(root, padding=14)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Wygenerowano automatycznie — sprawdź i popraw przed zapisem", wraplength=600).pack(anchor="w")
        ttk.Label(frame, text=f"Model: {model}\nWygenerowano (UTC): {generated_at}", wraplength=600).pack(anchor="w", pady=8)
        note = self.app.repo.get(note_id)
        if source_created_at is None and note is not None:
            source_created_at = note.created_at
        if note is None or note.content != source_content or note.created_at != source_created_at:
            ttk.Label(frame, text="Wynik nieaktualny: notatka została zmieniona lub usunięta.", wraplength=600).pack(anchor="w")
        text = ScrolledText(frame, wrap="word", font=("Segoe UI", 11), undo=True)
        text.pack(fill="both", expand=True)
        text.insert("1.0", summary)
        state = {"baseline": summary if saved else None}
        def close():
            if text.get("1.0", "end-1c") != state["baseline"] and not messagebox.askyesno("Wynik AI", "Odrzucić niezapisany wynik AI?", parent=root):
                return
            self.windows.discard(root)
            root.destroy()
        def save():
            try:
                value = text.get("1.0", "end-1c")
                self.app.repo.save_summary(note_id, value, model, generated_at, source_content, expected_created_at=source_created_at)
                state["baseline"] = value
                self.label.set(f"Zapisano streszczenie notatki #{note_id}")
            except (ValueError, OSError, sqlite3.Error) as error:
                messagebox.showerror("Nie zapisano wyniku AI", str(error), parent=root)
        ttk.Button(frame, text="Zapisz streszczenie", command=save).pack(side="left", pady=(8, 0))
        ttk.Button(frame, text="Zamknij", command=close).pack(side="right", pady=(8, 0))
        root.protocol("WM_DELETE_WINDOW", close)
        return root, text, save

    def close(self):
        if self.windows and not messagebox.askyesno("Wyniki AI", "Zamknąć aplikację wraz z otwartymi wynikami AI? Niezapisane wyniki zostaną odrzucone.", parent=self.app.root):
            return False
        self.closed = True
        if self.timer is not None:
            self.app.root.after_cancel(self.timer)
        return True
