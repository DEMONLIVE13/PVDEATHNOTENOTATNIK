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
