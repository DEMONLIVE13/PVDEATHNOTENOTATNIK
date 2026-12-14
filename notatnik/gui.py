"""Interfejs Tkinter; SQL pozostaje w repozytorium."""
import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk
from tkinter.scrolledtext import ScrolledText
from .repository import NoteRepository
from .ai_gui import AIController


class NoteApp:
    def __init__(self, root: tk.Tk, repository: NoteRepository):
        self.root = root
        self.repo = repository
        self.note_id = None
        self.original = ("", "")
        root.title("Inteligentny notatnik lokalny — Szymon Głogowski")
        root.geometry("980x620")
        root.minsize(720, 440)
        self.query = tk.StringVar()
        self.title = tk.StringVar()
        self.status = tk.StringVar(value="Gotowy. Dane przechowywane lokalnie.")
        self.dates = tk.StringVar(value="Nowa notatka")
        frame = ttk.Frame(root, padding=16)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Inteligentny notatnik", font=("Segoe UI", 19, "bold")).pack(anchor="w")
        ttk.Label(frame, text="Lokalna baza SQLite • Szymon Głogowski").pack(anchor="w", pady=(0, 12))
        self.ai_bar = ttk.Frame(frame)
        self.ai_bar.pack(fill="x", pady=(0, 10))
        self.ai = AIController(self)
        panes = ttk.Panedwindow(frame, orient="horizontal")
        panes.pack(fill="both", expand=True)
        left = ttk.Frame(panes, padding=(0, 0, 12, 0))
        right = ttk.Frame(panes, padding=(12, 0, 0, 0))
        panes.add(left, weight=2)
        panes.add(right, weight=3)
        ttk.Label(left, text="Szukaj w tytule lub treści").pack(anchor="w")
        entry = ttk.Entry(left, textvariable=self.query)
        entry.pack(fill="x", pady=5)
        entry.bind("<Return>", lambda event: self.search())
        bar = ttk.Frame(left)
        bar.pack(fill="x", pady=(0, 8))
        ttk.Button(bar, text="Szukaj", command=self.search).pack(side="left")
        ttk.Button(bar, text="Pokaż wszystkie", command=self.show_all).pack(side="left", padx=6)
        list_frame = ttk.Frame(left)
        list_frame.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(list_frame, columns=("title",), show="headings", selectmode="browse")
        self.tree.heading("title", text="Notatki — ostatnio zmienione")
        self.tree.column("title", width=280)
        scroll = ttk.Scrollbar(list_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self.select)
        ttk.Label(right, text="Tytuł").pack(anchor="w")
        self.title_entry = ttk.Entry(right, textvariable=self.title)
        self.title_entry.pack(fill="x", pady=(4, 10))
        ttk.Label(right, text="Treść notatki").pack(anchor="w")
        self.content = ScrolledText(right, wrap="word", undo=True, font=("Segoe UI", 11), width=35, height=12)
        self.content.pack(fill="both", expand=True, pady=4)
        ttk.Label(right, textvariable=self.dates, wraplength=430).pack(anchor="w", pady=6)
        buttons = ttk.Frame(right)
        buttons.pack(fill="x")
        for label, callback in [("Nowa", self.new), ("Zapisz", self.save), ("Anuluj zmiany", self.cancel)]:
            ttk.Button(buttons, text=label, command=callback).pack(side="left", padx=(0, 5))
        self.delete_button = ttk.Button(buttons, text="Usuń", command=self.delete, state="disabled")
        self.delete_button.pack(side="left")
        ttk.Label(frame, textvariable=self.status, wraplength=900).pack(anchor="w", pady=(12, 0))
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.bind("<Control-s>", lambda event: self.save())
        self.refresh()

    def values(self):
        return self.title.get(), self.content.get("1.0", "end-1c")

    def discard(self):
        return self.values() == self.original or messagebox.askyesno(
            "Niezapisane zmiany", "Odrzucić niezapisane zmiany?", parent=self.root)

    def error(self, error):
        messagebox.showerror("Nie udało się wykonać operacji", str(error), parent=self.root)

    def refresh(self):
        try:
            notes = self.repo.search(self.query.get())
        except (sqlite3.Error, OSError) as error:
            self.error(error)
            return
        self.tree.delete(*self.tree.get_children())
        for note in notes:
            self.tree.insert("", "end", iid=str(note.id), values=(note.title,))
        if self.note_id is not None and self.tree.exists(str(self.note_id)):
            self.tree.selection_set(str(self.note_id))
        self.status.set(f"Liczba wyników: {len(notes)}" if notes else "Brak notatek pasujących do wyszukiwania.")

    def load(self, note):
        self.note_id = note.id if note else None
        self.title.set(note.title if note else "")
        self.content.delete("1.0", "end")
        self.content.insert("1.0", note.content if note else "")
        self.content.edit_reset()
        self.original = self.values()
        self.dates.set(f"Utworzono (UTC): {note.created_at}\nZmieniono (UTC): {note.updated_at}" if note else "Nowa notatka")
        self.delete_button.configure(state="normal" if note else "disabled")

    def select(self, event=None):
        selection = self.tree.selection()
        if not selection or int(selection[0]) == self.note_id:
            return
        selected_id = int(selection[0])
        if not self.discard():
            self.tree.selection_remove(*selection)
            if self.note_id is not None and self.tree.exists(str(self.note_id)):
                self.tree.selection_set(str(self.note_id))
            return
        try:
            note = self.repo.get(selected_id)
            if note is None:
                raise ValueError("Notatka już nie istnieje. Odśwież listę.")
            self.load(note)
        except (ValueError, sqlite3.Error, OSError) as error:
            self.error(error)

    def new(self):
        if self.discard():
            self.tree.selection_remove(*self.tree.selection())
            self.load(None)
            self.title_entry.focus_set()

    def cancel(self):
        if self.discard():
            try:
                self.load(self.repo.get(self.note_id) if self.note_id is not None else None)
            except (sqlite3.Error, OSError) as error:
                self.error(error)

    def save(self):
        try:
            title, content = self.values()
            if self.note_id is None:
                self.note_id = self.repo.add(title, content)
            elif not self.repo.update(self.note_id, title, content):
                raise ValueError("Notatka już nie istnieje. Skopiuj treść i utwórz nową notatkę.")
            self.load(self.repo.get(self.note_id))
            self.refresh()
            self.status.set("Zapisano notatkę. " + self.status.get())
        except (ValueError, sqlite3.Error, OSError) as error:
            self.error(error)

    def delete(self):
        if self.note_id is None:
            return
        if not messagebox.askyesno("Usuwanie notatki", "Usunąć wybraną notatkę wraz z jej treścią i niezapisanymi zmianami?", parent=self.root):
            return
        try:
            self.repo.delete(self.note_id)
            self.load(None)
            self.refresh()
            self.status.set("Usunięto notatkę. " + self.status.get())
        except (sqlite3.Error, OSError) as error:
            self.error(error)

    def search(self):
        self.refresh()

    def show_all(self):
        self.query.set("")
        self.refresh()

    def close(self):
        if self.discard() and self.ai.close():
            self.root.destroy()


def run_gui(repository: NoteRepository):
    root = tk.Tk()
    NoteApp(root, repository)
    root.mainloop()
