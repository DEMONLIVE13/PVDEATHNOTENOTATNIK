from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
from typing import Iterator


@dataclass(frozen=True)
class Note:
    id: int
    title: str
    content: str
    created_at: str
    updated_at: str


class NoteRepository:
    """Każda operacja używa osobnej transakcji i zamyka połączenie."""

    def __init__(self, db_path: str | Path = "data/notes.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def initialize(self) -> None:
        with self.connect() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS notes (
                    id INTEGER PRIMARY KEY,
                    title TEXT NOT NULL CHECK(length(trim(title)) > 0),
                    content TEXT NOT NULL CHECK(length(trim(content)) > 0),
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)

            connection.execute("""
                CREATE TABLE IF NOT EXISTS ai_summaries (
                    note_id INTEGER PRIMARY KEY REFERENCES notes(id) ON DELETE CASCADE,
                    summary TEXT NOT NULL CHECK(length(trim(summary)) > 0),
                    model TEXT NOT NULL,
                    generated_at TEXT NOT NULL,
                    source_content TEXT NOT NULL
                )
            """)

    def get_summary(self, note_id: int) -> dict | None:
        with self.connect() as connection:
            row = connection.execute("SELECT * FROM ai_summaries WHERE note_id = ?", (note_id,)).fetchone()
        return dict(row) if row else None

    def save_summary(self, note_id: int, summary: str, model: str, generated_at: str, source_content: str, expected_created_at: str | None = None) -> None:
        if not summary.strip() or len(summary) > 10000:
            raise ValueError("Streszczenie musi zawierać od 1 do 10 000 znaków.")
        if not model.strip():
            raise ValueError("Brak nazwy modelu.")
        datetime.fromisoformat(generated_at)
        with self.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute("SELECT content, created_at FROM notes WHERE id = ?", (note_id,)).fetchone()
            if row is None:
                raise ValueError("Notatka została usunięta. Wynik nie został zapisany.")
            if expected_created_at is not None and row["created_at"] != expected_created_at:
                raise ValueError("Pierwotna notatka została zastąpiona. Wygeneruj nowe streszczenie.")
            if row["content"] != source_content:
                raise ValueError("Treść notatki zmieniła się. Wygeneruj nowe streszczenie.")
            connection.execute("""
                INSERT INTO ai_summaries(note_id, summary, model, generated_at, source_content)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(note_id) DO UPDATE SET summary=excluded.summary,
                model=excluded.model, generated_at=excluded.generated_at,
                source_content=excluded.source_content
            """, (note_id, summary.strip(), model, generated_at, source_content))

    @staticmethod
    def _validate(title: str, content: str) -> tuple[str, str]:
        if not isinstance(title, str) or not title.strip():
            raise ValueError("Tytuł nie może być pusty.")
        if not isinstance(content, str) or not content.strip():
            raise ValueError("Treść nie może być pusta.")
        return title.strip(), content

    def add(self, title: str, content: str) -> int:
        title, content = self._validate(title, content)
        now = datetime.now(timezone.utc).isoformat(timespec="microseconds")
        with self.connect() as connection:
            cursor = connection.execute(
                "INSERT INTO notes(title, content, created_at, updated_at) VALUES (?, ?, ?, ?)",
                (title, content, now, now),
            )
            return int(cursor.lastrowid)

    def get(self, note_id: int) -> Note | None:
        with self.connect() as connection:
            row = connection.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
        return Note(**dict(row)) if row else None

    def list_notes(self) -> list[Note]:
        with self.connect() as connection:
            rows = connection.execute("SELECT * FROM notes ORDER BY updated_at DESC, id DESC").fetchall()
        return [Note(**dict(row)) for row in rows]

    def search(self, phrase: str) -> list[Note]:
        # instr + casefold obsługują polskie litery i dosłowne znaki % oraz _.
        with self.connect() as connection:
            connection.create_function("casefold", 1, str.casefold)
            rows = connection.execute("""
                SELECT * FROM notes
                WHERE instr(casefold(title), ?) > 0 OR instr(casefold(content), ?) > 0
                ORDER BY updated_at DESC, id DESC
            """, (phrase.casefold(), phrase.casefold())).fetchall()
        return [Note(**dict(row)) for row in rows]

    def update(self, note_id: int, title: str, content: str) -> bool:
        title, content = self._validate(title, content)
        with self.connect() as connection:
            # Rezerwacja zapisu przed odczytem daty zapobiega wyścigowi aktualizacji.
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute("SELECT updated_at FROM notes WHERE id = ?", (note_id,)).fetchone()
            if row is None:
                return False
            now = max(datetime.now(timezone.utc), datetime.fromisoformat(row["updated_at"]) + timedelta(microseconds=1))
            cursor = connection.execute(
                "UPDATE notes SET title = ?, content = ?, updated_at = ? WHERE id = ?",
                (title, content, now.isoformat(timespec="microseconds"), note_id),
            )
            return cursor.rowcount == 1

    def delete(self, note_id: int) -> bool:
        with self.connect() as connection:
            return connection.execute("DELETE FROM notes WHERE id = ?", (note_id,)).rowcount == 1
