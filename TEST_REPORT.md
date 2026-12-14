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

## Próba rzeczywistego modelu

`ollama list` potwierdziła lokalną instalację i dostępność `qwen3:0.6b`.
Pierwsze wywołanie `/api/chat` przekroczyło timeout 60 s i zakończyło się
kontrolowanym błędem. Ponowienie z timeoutem 180 s również zakończyło się kontrolowanym timeoutem. Nie potwierdzono poprawnej odpowiedzi rzeczywistego modelu w tym środowisku.
Rzeczywistej poprawnej odpowiedzi modelu nie należy wnioskować z testów mockowanych.

## Scenariusze demonstracyjne

Szczegóły: `TEST_SCENARIOS.md`. Zawiera trzy reprezentatywne wejścia AI
z oczekiwanym sensem wyniku, scenariusze GUI i awarii oraz restart.
Historyczny materiał lab 10–11: `docs/kamien-milowy-2.pdf`.

Dodatkowa diagnostyka: `GET /api/tags` przez curl odpowiadał poprawnie,
lecz rzeczywisty `POST /api/chat` przez curl również przekroczył 40 s bez
odpowiedzi. Nie potwierdzono poprawnej generacji na działającej tu instalacji
Ollama. Jest to ograniczenie weryfikacji wersji; wymaga sprawdzenia lokalnego
serwera/runnera modelu przed demonstracją. Obsługę błędu i zachowanie CRUD
potwierdzono testami automatycznymi.
