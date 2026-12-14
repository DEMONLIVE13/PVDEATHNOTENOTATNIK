# Powtarzalne scenariusze testów końcowych

## Funkcja AI

Dla każdej notatki wygeneruj streszczenie i sprawdź wierność źródłu. Model może
użyć innych słów; oceniamy integrację, a nie identyczny tekst odpowiedzi.

| Wejście | Oczekiwany sens wyniku |
| --- | --- |
| Spotkanie projektowe odbędzie się w poniedziałek o 10.00. Szymon przygotuje testy. Do piątku trzeba ukończyć dokumentację. | Termin spotkania, odpowiedzialność za testy i termin dokumentacji, bez nowych faktów. |
| SQLite zapisuje notatki lokalnie. Ollama tworzy opcjonalne streszczenie. Brak serwera nie blokuje edycji. | Lokalny zapis, opcjonalne AI, niezależność CRUD od serwera. |
| Notatka O'Briena: zażółć gęślą jaźń. Zadanie wykonano w 100%. | Zachowanie polskich znaków i sensu tekstu; brak błędu apostrofu lub %. |

## GUI i awarie

| Próba | Oczekiwany wynik / dowód |
| --- | --- |
| Zapis pustego tytułu lub białej treści | Komunikat błędu, brak nowego rekordu, formularz pozostaje. |
| Edycja, zmiana zaznaczenia i odmowa odrzucenia zmian | Pierwotna notatka i wpisana treść pozostają w edytorze. |
| Usuń → Nie, następnie Usuń → Tak | Pierwsza próba nic nie kasuje; druga odświeża listę. |
| Restart po zapisie notatki i wyniku | Oba są dostępne po ponownym uruchomieniu. |
| Wyłączona Ollama (zamknij usługę przed próbą) | Komunikat połączenia lub timeoutu; dodanie i edycja nadal działają. |
| Model `model-ktory-nie-istnieje` w config.json | Komunikat z nazwą i instrukcją `ollama pull`; CRUD działa. |
| Timeout 0.01 s | Kontrolowany timeout; przycisk odzyskuje aktywność. |
| Dwa kliknięcia generowania podczas pracy | Jedna operacja, przycisk nieaktywny, widoczny stan. |
| Zmiana zaznaczenia podczas generowania | Wynik dotyczy oryginalnego ID; nie trafia do nowej notatki. |
| Zmiana źródłowej treści podczas pracy | Zapis wyniku jest odrzucony jako nieaktualny. |
| Usunięcie źródłowej notatki podczas pracy | Wynik nie może być zapisany do innej notatki. |
| Poprawa wyniku przed zapisem | Zapisana jest poprawiona wersja, treść użytkownika bez zmian. |
| Zły JSON, puste content, brak message, HTTP 500 | Testy mockowane wykrywają błąd, nie zapisują wyniku. |

## Uruchomienie automatyczne

`python -m unittest discover -s tests -v`. Dokładny zakres i wynik wykonania
opisano w TEST_REPORT.md. Awarii nie wywołujemy przez kasowanie modeli ani
zmianę danych użytkownika. Próby ręczne wykonuj na bazie demonstracyjnej.
