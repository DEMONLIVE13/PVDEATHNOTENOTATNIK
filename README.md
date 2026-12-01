# Death Note - inteligentny notatnik lokalny

## Laboratorium 10

Gotowy etap: model danych, inicjalizacja SQLite, repozytorium i operacje
create/read/update/delete z Pythona oraz testy na tymczasowej bazie.
Dodatkowo interfejs konsolowy i wyszukiwanie po tytule i treści.
GUI (lab 11) i Ollama (lab 12) nie są jeszcze zaimplementowane.

## Wymagania i uruchomienie

Python 3.10 lub nowszy. Brak zewnętrznych zależności; sqlite3, argparse,
dataclasses i unittest są częścią Pythona. Polecenia wykonuj w katalogu repozytorium:

```powershell
python -m notatnik init
python -m notatnik seed
python -m notatnik list
python -m notatnik add "Zakupy" "Kupić mleko i chleb"
python -m notatnik get 1
python -m notatnik update 1 "Plan nauki" "Powtórzyć parametryzowane zapytania SQL"
python -m notatnik search "SQL"
python -m notatnik delete 1
python -m unittest discover -s tests -v
```

Usunięcie wymaga wpisania `TAK`; inna odpowiedź anuluje operację.
Domyślna baza `data/notes.db` powstaje automatycznie, razem z katalogiem.
Można wskazać inny plik: `python -m notatnik --db data/demo.db seed`.
Ścieżki względne odnoszą się do bieżącego katalogu terminala.
`seed` działa tylko dla pustej bazy, aby przypadkowo nie powielać danych.
Dane pozostają po ponownym uruchomieniu. Bazy i pliki generowane są ignorowane przez Git.

## Model i przepływ danych

`notatnik/repository.py` zawiera niezmienny model `Note` i `NoteRepository`.
Tabela `notes`: `id INTEGER PRIMARY KEY`, `title`, `content`, `created_at`,
`updated_at`. Wszystkie pola tekstowe są wymagane. Tytuł i treść muszą być
niepuste; walidacja Pythona odrzuca również same białe znaki.
Daty mają format ISO 8601 z mikrosekundami i strefą UTC. Przy utworzeniu są
równe; aktualizacja zachowuje datę utworzenia i zwiększa datę modyfikacji.
Nieistniejące ID: `get` zwraca `None`, `update` i `delete` zwracają `False`.

Wartości trafiają do SQL przez parametry `?`. Kontekst transakcji zatwierdza
operację przy sukcesie i wycofuje ją przy wyjątku. `finally` zamyka połączenie
również po błędzie. Aktualizacja rezerwuje zapis przed odczytem daty.
Wyszukiwanie używa `casefold`, aby obsłużyć wielkość polskich liter,
oraz `instr`, aby `%` i `_` były zwykłymi znakami. Pusta fraza zwraca wszystkie
notatki. Lista jest sortowana od ostatniej modyfikacji.

Przykład użycia z Pythona:

```python
from notatnik import NoteRepository

repo = NoteRepository("data/example.db")
note_id = repo.add("Nauka", "SQLite i Python")
print(repo.get(note_id))
repo.update(note_id, "Nauka SQL", "Parametry zapytań")
repo.delete(note_id)
```

## Dane demonstracyjne i oczekiwane wyniki

`python -m notatnik --db data/demo.db seed` dodaje:

| Tytuł | Oczekiwany wynik |
| --- | --- |
| Plan nauki | Wyszukanie `SQLite` znajduje notatkę po treści. |
| Zażółć gęślą jaźń | Wyszukanie `GĘŚLĄ` lub `O'Brien` znajduje notatkę bez utraty znaków. |
| Postęp 100% | Wyszukanie `%` lub `_` znajduje tylko tę notatkę. |

## Testy i ograniczenia

Testy: `python -m unittest discover -s tests -v`.
Obejmują CRUD, brakujące ID, daty, restart, walidację, polskie znaki,
apostrof, próbę SQL injection, dosłowne wyszukiwanie, kolejność i rollback.
Każdy test ma osobny katalog tymczasowy; nie dotyka bazy użytkownika.
Raport wykonania jest w `TEST_REPORT.md`.

Ten etap działa całkowicie lokalnie, bez sieci, chmury i modelu AI.
Nie ma GUI ani integracji LLM. Nie realizuje jeszcze całego projektu 3.
Schemat jest tworzony idempotentnie; migracje wcześniejszych wersji nie są
potrzebne w pierwszej wersji. Nie obsługujemy baz `:memory:`, ponieważ każda
operacja celowo otwiera osobne połączenie z plikiem.

## Źródła, biblioteki i narzędzia

- Instrukcja zajęć: `projekt-3-notatnik.pdf`, etap lab 10.
- Zasady przedmiotu: `warunki-programowanie-v.pdf`.
- Python sqlite3: https://docs.python.org/3/library/sqlite3.html
- Python unittest: https://docs.python.org/3/library/unittest.html
- Biblioteki: wyłącznie standardowa biblioteka Pythona (brak zależności pip).
- Pomoc AI: OpenAI Codex przygotował implementację, testy i dokumentację oraz
  uruchomił weryfikację. Student powinien samodzielnie sprawdzić rozwiązanie
  i umieć wyjaśnić kod podczas obrony.
- Właściciel repozytorium: DEMONLIVE13. Dane autora do oddania uzupełnia student.

## Dziennik zmian

2026-12-01: pierwsza implementacja etapu lab 10: model, SQLite, CRUD,
wyszukiwanie, CLI, dane demonstracyjne i testy. Bez dopisywania fikcyjnej historii.
