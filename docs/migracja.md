# Jak przenieśliśmy ludwikc.net do OPE

## Punkt wyjścia

Pierwotna strona używała Material for MkDocs i wtyczek Publisher. Przed migracją do OPE produkcja działała już na Zensical 0.1.6. Wersja [4eb64b2](https://github.com/ludwikc/ludwikc.github.io/tree/4eb64b2/ludwikc-pov) zawierała 31 plików Markdown oraz ilustrację. Archiwum bloga powstawało w czasie budowania strony. Dawało to 32 adresy, wliczając stronę główną.

Pierwsze wdrożenie OPE omyłkowo użyło przykładowego vaulta jako strony głównej i oddzielnie dołączyło stare adresy. W docelowej konfiguracji wszystkie dokumenty trafiają do jednego planu OPE. Nie ma drugiego builda, scalania wyników, katalogu demo ani konfiguracji mkdocs.yml.

## Kolejność migracji

1. Sprawdź gałąź produkcyjną, konfigurację Pages i publiczny sitemap.xml. W tym przypadku lokalna kopia i zdalne main miały różne historie. Pracowaliśmy na osobnym drzewie roboczym z aktualnego main.
2. Zachowaj źródła. W tym projekcie `git diff 4eb64b2 -- ludwikc-pov` po migracji nie pokazuje żadnych zmian. Zachowane są również nazwy plików, oryginalne odnośniki i metadane.
3. Ustaw nazwę, URL i katalog ludwikc-pov w ope.toml. W zensical.toml skonfiguruj język i nawigację. Przekaż rendererowi tylko wybrane dokumenty za pośrednictwem OPE.
4. Oddziel istniejące publikacje od nowych notatek. Plik published-4eb64b2.json identyfikuje dokładne bajty historycznych materiałów publicznych. Importer w vendor/ope/src/ope/published.py sprawdza każdą ścieżkę i sumę SHA-256. Obsługuje wyłącznie ten zbiór bez pola publish. Nie rozszerzaj go automatycznie.
5. OPE przelicza linki w kopii roboczej, wyodrębnia osadzone obrazy PNG, buduje indeksy oraz archiwum bloga i renderuje stronę przez Zensical 0.1.7. W źródłach pozostają oryginalne treści. Na stronie głównej motyw wyświetla dodatkowo dane z home.toml.
6. Uruchom `make build`. OPE sprawdza linki, zasoby, indeks wyszukiwania i mapę strony. Dodatkowy test verify_site.py sprawdza domenę, własną treść oraz brak stron demonstracyjnych.
7. Po zmianie na main GitHub Actions buduje paczkę z CNAME i publikuje ją przez Pages. Sprawdź stronę główną, blog, wyszukiwarkę i stare adresy. Przy wycofaniu zmian wybierz sprawdzoną wersję z własnymi treściami. Commit 3014c3c zawierał przykładowy vault.

## Jak pracować z dokumentami po migracji

Zmiana treści strony głównej nad artykułem wymaga tylko edycji [home.toml](../home.toml). Zobacz [szablony i instrukcję](strona-glowna.md).

Nową notatkę przygotuj poza publicznym repozytorium. Dopiero po świadomej decyzji o publikacji ustaw w jej nagłówku zwykłe YAML `publish: true`. Do publikacji potrzebna jest też akceptacja konkretnej wersji. Osoba sprawdzająca oblicza sumę poleceniem `shasum -a 256 ludwikc-pov/nazwa.md` i zapisuje ją w revisions.json pod kluczem `nazwa.md`. Ścieżki są względne wobec katalogu ludwikc-pov. Osobno sprawdź każdy załącznik. Zwykłe notatki OPE obsługują WikiLinki między zatwierdzonymi notatkami. Do historycznych stron użyj pełnego publicznego URL.

Aby zastąpić historyczny dokument nową wersją, wycofaj jego wpis z historycznej listy i użyj normalnej procedury zatwierdzenia. Utrzymaj dotychczasową ścieżkę i slug. Jeśli dokument bierze udział w indeksie bloga lub jest celem linków historycznych, dostosuj również te zależności w importerze i przetestuj wynik przed publikacją. Historyczne dokumenty obsługują składnię, której zwykłe notatki OPE mogą nie przyjmować. Sama zmiana sumy w pliku historycznym nie jest procedurą zatwierdzenia.

Wszystko wysłane do publicznego repozytorium jest widoczne w historii Git, nawet jeśli OPE pominie dany plik. Przechowuj prywatne materiały osobno.
