# Raport testów - lab 10

Data: 2026-12-01. Środowisko: Windows, Python 3.12.10.

- `python -m unittest discover -s tests -v`: **10/10 testów OK**.
- Scenariusz CLI na bazie tymczasowej: init, seed, list, get, update,
  search, anulowanie delete, potwierdzone delete, brakujące ID i pusty tytuł:
  **11/11 kroków OK**, sprawdzone kody zakończenia.
- Każde wywołanie CLI działało w osobnym procesie, co potwierdza trwałość danych.
- `python -X utf8 -m notatnik --help`: OK.
- W środowisku testowym wyjście przekierowane domyślnie używa cp1252;
  do odczytu polskich komunikatów użyto standardowej opcji Pythona `-X utf8`.
- GUI i LLM: poza zakresem laboratorium 10, nie testowano.

Testy repozytorium sprawdzają automatyczne i ponowne tworzenie schematu,
CRUD, daty UTC, brakujące ID, trwałość po ponownym otwarciu, walidację,
polskie znaki, apostrofy, SQL injection, wyszukiwanie dosłowne, sortowanie,
ograniczenia SQLite i wycofanie całej transakcji po błędzie.

## Weryfikacja lab 11 — 2026-12-07

Windows, Python 3.12.10, Tk 8.6.15.
`python -m unittest discover -s tests -v`: **12/12 testów OK**.
Dwa nowe testy uruchamiają prawdziwe widżety Tk na tymczasowej bazie:
CRUD, walidacja pustego tytułu, odświeżanie listy, wyszukiwanie po treści,
brak wyników, odmowa usunięcia, anulowanie edycji, ponowne otwarcie bazy,
usunięcie i odmowa odrzucenia zmian przy przełączaniu notatek.
Dialogi potwierdzenia i błędów są mockowane; testy nie wymagają klikania.
Nie wykonano ręcznej oceny wyglądu okna ani integracji LLM (lab 12).
