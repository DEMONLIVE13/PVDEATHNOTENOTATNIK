# Inteligentny notatnik lokalny

Autor: **Szymon Głogowski**. Projekt 3, Programowanie V, laboratoria 10–12.

Aplikacja do tworzenia, edycji, wyszukiwania i usuwania notatek w SQLite.
Opcjonalne streszczanie przez lokalną Ollama działa w tle. Notatnik działa
również bez serwera i bez modelu AI.

## Wymagania i uruchomienie

Python 3.10+ z Tkinter i SQLite. Brak zależności pip — tylko biblioteka
standardowa Pythona. W instalatorze Pythona na Windows pozostaw obsługę Tcl/Tk.
Na Linux może być potrzebny pakiet systemowy `python3-tk`.

Rozpakuj ZIP albo sklonuj repozytorium i otwórz terminal w katalogu projektu:

```powershell
python -m notatnik
```

Baza `data/notes.db` i katalog powstają automatycznie. Możesz użyć innej bazy:

```powershell
python -m notatnik --db data/demo.db seed
python -m notatnik --db data/demo.db gui
```

`seed` dodaje trzy przykłady tylko do pustej bazy. Ścieżki względne odnoszą się
do katalogu, z którego uruchamiasz aplikację. Dane pozostają po restarcie.
Istniejąca baza z lab 10/11 jest rozszerzana o tabelę streszczeń, bez kasowania
notatek. Przed przeniesieniem danych zachowaj kopię pliku bazy przy zamkniętej aplikacji.

## Obsługa notatnika

1. Kliknij **Nowa**, wpisz tytuł i treść, następnie **Zapisz** (także Ctrl+S).
2. Kliknięcie notatki na liście otwiera formularz. Zmień dane i zapisz.
3. **Szukaj** / Enter filtruje po tytule i treści. **Pokaż wszystkie** czyści filtr.
4. **Anuluj zmiany** przywraca ostatni zapis. Zmiana notatki, utworzenie nowej
   i zamknięcie okna wymagają potwierdzenia odrzucenia niezapisanych zmian.
5. **Usuń** wymaga potwierdzenia. Odmowa zachowuje notatkę i formularz.

Puste tytuły i treści są odrzucane. Lista odświeża się po zapisie i usunięciu,
z zachowaniem filtra. Notatka, która przestaje pasować do filtra, pozostaje
w formularzu, ale znika z wyników. Daty są wyświetlane w UTC.

## Instalacja i konfiguracja lokalnej AI

Zainstaluj Ollama z https://ollama.com/download, uruchom ją, następnie:

```powershell
ollama pull qwen3:0.6b
ollama list
```

Jeżeli serwer nie działa, uruchom `ollama serve` w osobnym terminalu
(albo aplikację Ollama na Windows). Nie uruchamiaj drugiego serwera, jeśli
aplikacja już nasłuchuje na porcie 11434.

Domyślny model to **qwen3:0.6b**. Mały model umożliwia demonstrację lokalną,
ale może tworzyć niedokładne streszczenia. Konfiguracja w `config.json`:

```json
{
  "model": "qwen3:0.6b",
  "timeout_seconds": 60
}
```

Plik jest odczytywany przy każdym kliknięciu funkcji AI. Możesz podać nazwę
innego pobranego lokalnego modelu. Timeout ma zakres większy od 0 do 600 s.
Brak pliku oznacza wartości domyślne. Błędna konfiguracja blokuje wyłącznie AI.
Modele oznaczone nazwą zawierającą `cloud` są odrzucane.

Zapisz notatkę i kliknij **Streść lokalnie (AI)**. Pojawia się stan
„Przetwarzanie…”, a przycisk jest blokowany do zakończenia lub timeoutu.
Możesz nadal edytować inne notatki, wyszukiwać i wykonywać CRUD.
Wynik pojawia się w osobnym oknie, oznaczony jako wygenerowany automatycznie,
z nazwą modelu i datą wygenerowania. Popraw tekst i kliknij **Zapisz streszczenie**.
Zamknięcie bez zapisu wymaga potwierdzenia. **Zapisane streszczenie** otwiera
wynik ponownie, także po restarcie aplikacji. Każda notatka ma jedno zapisane
streszczenie; zatwierdzony kolejny wynik zastępuje poprzedni.

Wynik AI jest oddzielony od treści użytkownika i nigdy jej nie nadpisuje.
Po zmianie źródłowej treści zapis starego wyniku jest blokowany. Starsze zapisane
streszczenie pozostaje dostępne z ostrzeżeniem o nieaktualności. Zmiana zaznaczenia
podczas generowania nie przypisuje wyniku do innej notatki. Usunięcie notatki usuwa
również jej zapisane streszczenie. Wynik otrzymany po timeoutcie jest ignorowany.

## Prywatność i odporność

Żądania trafiają wyłącznie do `127.0.0.1:11434/api/chat`. Klient nie korzysta
z proxy, przekierowań ani usług chmurowych. Pobranie modelu wymaga sieci;
samo streszczanie odbywa się lokalnie. Aplikacja nie zapisuje treści w logach.
Nie wymaga konta, haseł ani klucza API.

Brak serwera, brak modelu, timeout, błąd HTTP, pusty wynik, zły JSON i zły format
odpowiedzi dają kontrolowany komunikat. AI nie kasuje notatek ani nie blokuje CRUD.
Limit wejścia AI: 2800 bajtów UTF-8 (polskie litery mogą zajmować więcej niż jeden bajt); wynik: 10 000 znaków; odebrany JSON: 1 MB.
CRUD nie ma tych limitów. Generowanie używa kontekstu 4096 tokenów, limitu 512 tokenów odpowiedzi i temperatury 0.2
oraz wyłączone myślenie modelu. Nie gwarantujemy identycznych odpowiedzi
ani idealnej poprawności modelu; wynik jest edytowalny przed zapisem.

## Architektura i SQLite

- `repository.py`: model `Note`, parametryzowane zapytania `?`, transakcje,
  inicjalizacja tabel, osobne połączenie na operację i zamknięcie w `finally`.
- `gui.py`: lista, formularz, walidacja i zdarzenia Tkinter/ttk.
- `assistant.py`: HTTP do Ollama, celowa instrukcja, walidacja i kontrolowane błędy.
- `config.py`: model i timeout poza kodem, walidacja konfiguracji.
- `ai_gui.py`: worker `threading`, `queue.Queue`, odbieranie przez `root.after`.
  Worker nie dotyka widżetów. Dodatkowy limit całej operacji chroni GUI przed
  etapowym timeoutem socketu. Wątek jest daemonem, więc nie zatrzymuje zamknięcia.

Tabela `notes`: ID, tytuł, treść, daty utworzenia i modyfikacji (ISO 8601, UTC).
Aktualizacja zachowuje datę utworzenia i zwiększa datę modyfikacji.
Tabela `ai_summaries`: ID notatki (FK z ON DELETE CASCADE), streszczenie,
model, data wygenerowania i źródłowa treść. Zapis wyniku sprawdza aktualność
źródła w tej samej transakcji. Inicjalizacja jest idempotentna.

Wyszukiwanie używa `casefold` (polskie litery) i `instr` (dosłowne `%` oraz `_`).
Pusta fraza zwraca wszystkie rekordy. Sortowanie: data modyfikacji malejąco.
Repozytorium jest przeznaczone do plików SQLite, nie do baz `:memory:`.

## Konsola i dane demonstracyjne

```powershell
python -m notatnik init
python -m notatnik seed
python -m notatnik list
python -m notatnik add "Zakupy" "Kupić mleko i chleb"
python -m notatnik get 1
python -m notatnik update 1 "Plan nauki" "SQLite i Python"
python -m notatnik search "SQL"
python -m notatnik delete 1
```

Używaj ID zwróconego przy dodaniu. Konsolowe usunięcie wymaga wpisania `TAK`.
W terminalach z kodowaniem nieobsługującym polskich znaków dodaj `-X utf8`
po `python`, np. `python -X utf8 -m notatnik list`.

| Dane seed | Oczekiwany wynik |
| --- | --- |
| Plan nauki | Wyszukanie `SQLite` znajduje notatkę po treści. |
| Zażółć gęślą jaźń | Wyszukanie `GĘŚLĄ` lub `O'Brien` działa bez utraty znaków. |
| Postęp 100% | Wyszukanie `%` lub `_` znajduje tylko tę notatkę. |

## Testy i demonstracja

```powershell
python -m unittest discover -s tests -v
```

Testy działają bez Ollama i bez pobierania modelu. Używają baz tymczasowych,
prawdziwych widżetów Tk oraz mocków HTTP/dialogów. Na Linux bez pulpitu
potrzebny jest ekran wirtualny (np. Xvfb). Raport: `TEST_REPORT.md`.
Powtarzalne przypadki AI i awarii: `TEST_SCENARIOS.md`.

Demonstracja: dodaj, otwórz, edytuj, wyszukaj, sprawdź pusty formularz,
anuluj usunięcie, uruchom ponownie, wygeneruj streszczenie, popraw je i zapisz,
uruchom ponownie i otwórz zapisany wynik. Następnie ustaw nieistniejący model
oraz krótki timeout i pokaż, że po błędzie notatki nadal działają.

## Źródła i narzędzia

- Instrukcja projektu `projekt-3-notatnik.pdf` i zasady `warunki-programowanie-v.pdf`.
- SQLite: https://docs.python.org/3/library/sqlite3.html
- Tkinter: https://docs.python.org/3/library/tkinter.html
- Wątki: https://docs.python.org/3/library/threading.html
- Kolejka: https://docs.python.org/3/library/queue.html
- Testy: https://docs.python.org/3/library/unittest.html
- Ollama Chat API: https://docs.ollama.com/api/chat
- Zewnętrzny klient Python Ollama nie jest wymagany; HTTP obsługuje biblioteka standardowa.
- Pomoc AI: OpenAI Codex przygotował implementację, testy i dokumentację oraz uruchomił weryfikację.

## Historia zmian

- 2026-12-01: lab 10 — SQLite, CRUD, konsola i testy.
- 2026-12-07: lab 11 — Tkinter/ttk, wyszukiwanie i ochrona niezapisanych zmian.
- 2026-12-14: lab 12 — lokalna Ollama, worker, timeout, obsługa awarii,
  edytowalny wynik AI, trwały zapis, migracja i testy. Usunięcie wskazanego zdania z README.

## Potwierdzona integracja Ollama — 2026-12-14

Naprawiono timeouty przez jawne przekazanie `num_ctx: 4096` w każdym żądaniu.
W poprzedniej konfiguracji model ładował kontekst 40960 tokenów i zajmował
około 5,6 GB pamięci, częściowo na CPU. Po poprawce: około 932 MB i 100% GPU.
Nie zmieniamy globalnych ustawień Ollama ani innych modeli.

Próba poprawionego klienta zwróciła wynik w 1,55 s. Trzy rzeczywiste próby
przez worker GUI trwały 1,74 s, 0,52 s i 0,55 s. Potwierdzono poprawienie
wyniku przed zapisem, trwałość po ponownym otwarciu bazy, zachowanie źródła
oraz działanie CRUD i pętli zdarzeń podczas generowania.
Surowe wyniki i pomiary: `docs/ollama-smoke.json`.

Opcjonalne ponowienie na lokalnej Ollama:

```powershell
python -X utf8 -m scripts.smoke_ollama
```

Skrypt korzysta z bazy tymczasowej i trzech jawnych przykładów. Nie dotyka
bazy użytkownika. Wymaga działającej Ollama i modelu z `config.json`.
Mały model może powtarzać tekst lub dopisać szczegół, dlatego wyniki
pozostają edytowalne. Test integracji potwierdza przepływ, nie bezbłędność AI.

Źródło parametrów kontekstu: https://docs.ollama.com/context-length

2026-12-14: poprawka 1.0.1 — ograniczenie kontekstu i budżetu wejścia,
potwierdzone testy rzeczywistego modelu oraz skrypt ponowienia testu.
