"""Uruchom: python -m notatnik --help."""
import argparse
import sqlite3
from .repository import NoteRepository


def main() -> int:
    parser = argparse.ArgumentParser(description="Inteligentny notatnik lokalny, lab 10–11")
    parser.add_argument("--db", default="data/notes.db", help="Ścieżka pliku SQLite")
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("gui", help="Otwórz okno notatnika")
    commands.add_parser("init", help="Utwórz bazę")
    commands.add_parser("list", help="Lista notatek")
    for name in ("add", "update"):
        command = commands.add_parser(name)
        if name == "update":
            command.add_argument("id", type=int)
        command.add_argument("title")
        command.add_argument("content")
    for name in ("get", "delete"):
        command = commands.add_parser(name)
        command.add_argument("id", type=int)
    commands.add_parser("search").add_argument("phrase")
    commands.add_parser("seed", help="Dodaj trzy przykładowe notatki do pustej bazy")
    args = parser.parse_args()
    try:
        repo = NoteRepository(args.db)
        if args.command in (None, "gui"):
            from .gui import run_gui
            run_gui(repo)
        elif args.command == "init":
            print("Baza gotowa:", repo.db_path)
        elif args.command == "add":
            print("Dodano notatkę, ID:", repo.add(args.title, args.content))
        elif args.command == "update":
            if not repo.update(args.id, args.title, args.content):
                print("Nie znaleziono notatki.")
                return 1
            print("Zaktualizowano notatkę.")
        elif args.command == "delete":
            if repo.get(args.id) is None:
                print("Nie znaleziono notatki.")
                return 1
            if input("Usunąć notatkę? Wpisz TAK: ") != "TAK":
                print("Anulowano.")
            else:
                print("Usunięto." if repo.delete(args.id) else "Nie znaleziono notatki.")
        elif args.command == "seed":
            if repo.list_notes():
                print("Dane demonstracyjne można dodać tylko do pustej bazy.")
                return 1
            for title, content in [
                ("Plan nauki", "SQLite: CREATE, SELECT, UPDATE, DELETE."),
                ("Zażółć gęślą jaźń", "Notatka O'Briena z polskimi znakami."),
                ("Postęp 100%", "Znak _ oraz % powinien być wyszukiwany dosłownie."),
            ]:
                repo.add(title, content)
            print("Dodano trzy notatki demonstracyjne.")
        else:
            notes = ([repo.get(args.id)] if args.command == "get" else
                     repo.search(args.phrase) if args.command == "search" else repo.list_notes())
            if notes == [None]:
                print("Nie znaleziono notatki.")
                return 1
            for note in notes:
                print(f"[{note.id}] {note.title}\n{note.content}\nUtworzono: {note.created_at}\nZmieniono: {note.updated_at}\n")
            if not notes:
                print("Brak notatek.")
        return 0
    except (ValueError, sqlite3.Error, OSError) as error:
        print(f"Błąd: {error}")
        return 1
    except (EOFError, KeyboardInterrupt):
        print("\nAnulowano.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
