# Inteligentny notatnik lokalny

## Laboratoria 10–11

Gotowy etap: model danych, inicjalizacja SQLite, repozytorium i operacje
create/read/update/delete z Pythona oraz testy na tymczasowej bazie.
Dodatkowo interfejs konsolowy i wyszukiwanie po tytule i treści.
GUI Tkinter (lab 11) jest gotowe. Ollama pozostaje na lab 12.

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
GUI działa bez modelu. Integracja LLM pozostaje na lab 12.
Schemat jest tworzony idempotentnie; migracje wcześniejszych wersji nie są
potrzebne w pierwszej wersji. Nie obsługujemy baz `:memory:`, ponieważ każda
operacja celowo otwiera osobne połączenie z plikiem.

## Źródła, biblioteki i narzędzia

- Instrukcja zajęć: `projekt-3-notatnik.pdf`, etapy lab 10–11.
- Zasady przedmiotu: `warunki-programowanie-v.pdf`.
- Python sqlite3: https://docs.python.org/3/library/sqlite3.html
- Python unittest: https://docs.python.org/3/library/unittest.html
- Biblioteki: wyłącznie standardowa biblioteka Pythona (brak zależności pip).
- Pomoc AI: OpenAI Codex przygotował implementację, testy i dokumentację oraz
  uruchomił weryfikację. Student powinien samodzielnie sprawdzić rozwiązanie
  i umieć wyjaśnić kod podczas obrony.
- Autor: Szymon Głogowski.

## Dziennik zmian

2026-12-01: pierwsza implementacja etapu lab 10: model, SQLite, CRUD,
wyszukiwanie, CLI, dane demonstracyjne i testy. Bez dopisywania fikcyjnej historii.

## GUI — laboratorium 11

Uruchom okno: `python -m notatnik` lub `python -m notatnik gui`.
Własna baza: `python -m notatnik --db data/demo.db gui`.
Wymagany Tkinter (w standardowej instalacji Pythona na Windows zazwyczaj jest
już dostępny; na Linux może wymagać pakietu systemowego python3-tk).

- Nowa: pusty formularz; wpisz tytuł i treść, następnie Zapisz (Ctrl+S).
- Kliknięcie notatki na liście otwiera szczegóły. Zapisz aktualizuje rekord.
- Szukaj / Enter filtruje po tytule i treści. Pokaż wszystkie usuwa filtr.
- Po zapisie lista odświeża się z zachowaniem filtra. Notatka, która przestała
  pasować do filtra, znika z listy, ale pozostaje otwarta w formularzu.
- Pusty tytuł lub treść wywołuje komunikat; formularz zachowuje wpisane dane.
- Anuluj zmiany przywraca ostatni zapis. Nowa, zmiana wybranej notatki
  i zamknięcie okna pytają o odrzucenie niezapisanych zmian.
- Usuń wymaga potwierdzenia. Odmowa zachowuje rekord i formularz.
- Daty są opisane jako UTC. Status pokazuje liczbę wyników lub brak notatek.

SQL jest wyłącznie w repozytorium; `notatnik/gui.py` zawiera widżety i obsługę
zdarzeń. Nie ma połączenia z Ollama ani zależności od serwera modelu.
Testy GUI tworzą prawdziwe widżety Tk; okna dialogowe mają mockowane odpowiedzi.
W środowisku bez pulpitu testy GUI wymagają wirtualnego ekranu (np. Xvfb).

Scenariusz demonstracji: dodaj notatkę, otwórz ją, zmień treść, wyszukaj po
fragmencie treści, anuluj usunięcie, zamknij i ponownie uruchom aplikację,
sprawdź zapisane dane, następnie potwierdź usunięcie. Sprawdź również pusty
formularz i odmowę odrzucenia niezapisanych zmian.

2026-12-07: lab 11 — GUI Tkinter/ttk, CRUD, wyszukiwanie, walidacja,
potwierdzenia, ochrona niezapisanej treści i testy przepływu GUI.
Pomoc OpenAI Codex obejmowała również implementację i testy etapu lab 11.