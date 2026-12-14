# Raport testów końcowych

Data: 2026-12-14. Windows, Python 3.12.10, Tkinter/Tk 8.6.

## Testy automatyczne

Polecenie: `python -X utf8 -m unittest discover -s tests -v`.
Wynik: **31/31 testów OK**.

- Repozytorium: CRUD, walidacja, daty UTC, restart, apostrof, polskie znaki,
  SQL injection, dosłowne wyszukiwanie, kolejność i rollback.
- Wyniki AI: trwałość po ponownym otwarciu, poprawiona wersja, kasowanie
  kaskadowe, migracja bazy z lab 11, odrzucenie nieaktualnego źródła i wyniku
  dla ID ponownie użytego po usunięciu notatki.
- HTTP (mocki): poprawna struktura żądania, lokalny adres, nieistniejący model,
  brak połączenia, HTTP 500, timeout, błędny JSON i format, pusta i nadmierna
  odpowiedź, limit wejścia i walidacja konfiguracji.
- GUI (prawdziwe widżety Tk, mockowane dialogi/LLM): CRUD, wyszukiwanie,
  walidacja, anulowanie, ochrona zmian, praca w tle, blokada duplikatów,
  CRUD podczas generowania, przypisanie do pierwotnego ID, timeout całej
  operacji, ignorowanie spóźnionego wyniku, błąd AI bez utraty treści,
  poprawianie i jawny zapis wyniku oraz odrzucenie nieaktualnego zapisu.

Każdy test używa bazy tymczasowej. Testy nie wymagają serwera ani modelu.
Nie traktujemy mocków jako dowodu jakości rzeczywistego streszczenia.

## Rzeczywista Ollama — poprawka 1.0.1

Wcześniejsze wywołania z domyślnym kontekstem 40960 tokenów przekraczały
60/180 s. `ollama ps` pokazała 5,6 GB i dzielenie obliczeń CPU/GPU.
Jawne `num_ctx: 4096` ograniczyło pamięć do około 932 MB (100% GPU).

Potwierdzono generowanie rzeczywistym kodem aplikacji: 1,55 s.
Skrypt `python -X utf8 -m scripts.smoke_ollama` wykonał trzy próby
przez prawdziwy worker i widżety Tkinter: **3/3 OK**, czasy 1,74 s,
0,52 s i 0,55 s. Każda próba wykonała CRUD podczas generowania,
przetwarzała zdarzenia Tk, otworzyła wynik AI, poprawiła tekst,
zapisała go i odczytała po ponownym otwarciu bazy. Treść źródła
pozostała bez zmian. Baza była tymczasowa.

Dowód: `docs/ollama-smoke.json` zawiera wejścia, rzeczywiste wyniki,
czasy i liczbę iteracji GUI. Mały model nie zawsze przestrzega formy
trzech punktów; wyniki mogą wymagać korekty. Testy nie stanowią dowodu
bezbłędności streszczeń. Test nie wymagał zmiany globalnych ustawień Ollama.

## Scenariusze demonstracyjne

Szczegóły: `TEST_SCENARIOS.md`. Zawiera trzy reprezentatywne wejścia AI
z oczekiwanym sensem wyniku, scenariusze GUI i awarii oraz restart.
Historyczny materiał lab 10–11: `docs/kamien-milowy-2.pdf`.
