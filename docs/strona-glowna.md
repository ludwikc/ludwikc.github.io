# Jak zrobić własną stronę główną w OPE

Na ludwikc.net górna część strony i dokument pod nią mają osobne źródła. W pliku `home.toml` ustawiasz nagłówek, przycisk i listę odnośników. OPE wstawia je nad tekstem z `ludwikc-pov/index.md`. Dzięki temu możesz zmienić pierwsze wrażenie bez przerabiania artykułów.

Ta instrukcja dotyczy wersji OPE dołączonej do repozytorium [ludwikc.github.io](https://github.com/ludwikc/ludwikc.github.io). Obsługę pliku `home.toml` dodaliśmy w tym projekcie. Sam Zensical nie odczytuje tego pliku.

## 1. Wybierz, co czytelnik ma zrobić

| Dla kogo | Plik | Najważniejszy przycisk | Co umieścić obok |
| --- | --- | --- | --- |
| Founder lub solopreneur | [founder.toml](../templates/founder.toml) | Umów rozmowę lub wypróbuj produkt | Problem klienta, sposób współpracy i konkretny rezultat |
| Programista | [developer.toml](../templates/developer.toml) | Otwórz repozytorium | Instalacja, pierwsze uruchomienie i działający przykład |
| Pisarz | [writer.toml](../templates/writer.toml) | Przeczytaj rozdział | Trzy teksty, od których warto zacząć |

Na ludwikc.net działa wariant pisarski. Wszystkie osoby, oferty, komendy i adresy w przykładowych szablonach są fikcyjne. Własne treści wpisz przed publikacją.

## 2. Uruchom podgląd

Potrzebujesz Git, Make i uv na macOS albo Linuksie. W świeżej kopii repozytorium uruchom poniższe polecenia. Jeśli masz już aktualną kopię, zacznij od utworzenia gałęzi.

```sh
git clone https://github.com/ludwikc/ludwikc.github.io.git moja-strona
cd moja-strona
git switch -c moja-glowna
make serve
```

Otwórz [podgląd lokalny](http://127.0.0.1:8000/). W drugim terminalu przejdź do tego samego katalogu. Zapisz kopię ustawień i skopiuj wybrany wzór. Polecenie z opcją -n chroni wcześniejszą kopię przed nadpisaniem.

```sh
cp -n home.toml home.local.toml
cp templates/writer.toml home.toml
```

Aby wrócić do własnych ustawień, wykonaj `cp home.local.toml home.toml`. Plik kopii jest ignorowany przez Git.

## 3. Wypełnij pola własną treścią

Przykład korzysta z istniejących adresów ludwikc.net. Możesz wkleić go w całości do `home.toml`.

```toml
layout = "writer"
author = "Ludwik C. Siadlak"
headline = "Punkt"
accent = "widzenia"
intro = "Nie jestem Twoim guru. To jest moja perspektywa. Mogę się mylić."
action = "Otwórz Digital Garden"
url = "/digital-garden/digital-garden/"
section = "Z moich notatek"

[[links]]
title = "Moving Obsidian Notes"
detail = "Obsidian"
url = "/digital-garden/moving-obsidian-notes/"
```

- **layout** wybiera styl. Dostępne wartości to `founder`, `developer` i `writer`.
- **author** podpisuje stronę Twoim nazwiskiem lub nazwą projektu.
- **headline** i **accent** tworzą wspólny nagłówek. Wyróżnij drugą część. Najpierw przeczytaj obie razem na głos.
- **intro** odpowiada na pytanie, co czytelnik znajdzie dalej. Wystarczą dwa konkretne zdania.
- **action** nazywa czynność. Pole **url** nad pierwszym blokiem `[[links]]` podaje cel przycisku.
- **section** podpisuje listę. Powiel cały blok `[[links]]` dla każdego materiału. Zachowaj przynajmniej jeden. Kolejność bloków decyduje o kolejności linków.

Link wewnętrzny zaczyna się i kończy ukośnikiem, np. `/blog/`. OPE sprawdza jego obecność w planie strony. Adres zewnętrzny powinien zaczynać się od `https://`. Otwórz go samodzielnie, ponieważ sprawdzenie formatu nie potwierdza dostępności strony.

## 4. Dopracuj swój wariant

### Founder lub solopreneur

W nagłówku nazwij zmianę, którą klient zauważy. Zamiast „Konsulting strategiczny” spróbuj „Mniej pracy po godzinach”. W opisie podaj odbiorcę i pierwszy krok. Niech pierwszy odnośnik pokazuje zakres usługi, drugi sposób wdrożenia, a trzeci przykład zrealizowanej pracy. Wyniki liczbowe podawaj tylko wtedy, gdy możesz je udokumentować.

### Programista

Zacznij od zadania, które wykonuje projekt. W polu `detail` umieść jedną krótką komendę, a w `title` jej efekt. Szablon sam dodaje znak zachęty. Komendy są wyświetlane jako tekst. Przed publikacją przetestuj je w czystym środowisku i sprawdź, czy repozytorium otwiera się bez logowania.

### Pisarz

Wybierz jedno zdanie, które dobrze oddaje Twój głos. Przycisk niech prowadzi prosto do tekstu. W polu `detail` wpisz gatunek albo nazwę cyklu. Wybierz tekst wprowadzający, tekst pokazujący Twoją perspektywę i tekst, po którym warto zostać na dłużej.

## 5. Sprawdź i opublikuj

Na telefonie sprawdź podział nagłówka na wiersze. Na komputerze przejdź do każdego linku klawiszem Tab. Kliknij główny przycisk, otwórz wyróżnione materiały i wyszukaj fragment własnego artykułu. Sprawdź, czy w pliku nie zostało `example.com`.

Zatrzymaj podgląd przez Ctrl+C. Następnie sprawdź build i różnice.

```sh
make build
git diff -- home.toml
git add home.toml
git commit -m "Personalize the OPE homepage"
git push -u origin moja-glowna
```

W tym repozytorium publikację uruchamia dopiero zmiana na gałęzi `main`. Po przeglądzie połącz gałąź i sprawdź wynik zadania docs w GitHub Actions. Repozytorium jest publiczne. Nie umieszczaj w nim prywatnych szkiców, także na bocznej gałęzi.

## Co zrobić, kiedy coś nie działa

| Objaw | Rozwiązanie |
| --- | --- |
| invalid_home_url | Sprawdź dokładny adres w public/sitemap.xml lub użyj pełnego adresu HTTPS. |
| missing_home_field | Uzupełnij wszystkie pola główne przed pierwszym blokiem linku. |
| missing_home_links | Dodaj co najmniej jeden pełny blok linku. |
| published_revision_changed | Zmienił się dokument z wcześniejszej publikacji. Porównaj go z wersją w Git i sprawdź zasady migracji. Zmiana nagłówka wymaga tylko home.toml. |
| W podglądzie nadal widać poprzedni układ | Sprawdź, czy edytujesz home.toml w katalogu, z którego działa make serve. Uruchom podgląd ponownie po zmianie konfiguracji. |

## Zmiana wyglądu i przeniesienie do innego projektu

Strukturę nagłówka definiuje `theme/main.html`, a kolory, typografię i szerokości `theme/home.css`. Pliki WOFF2 zawierają lokalne fonty. Przy przenoszeniu motywu zachowaj licencje w CSS. Ustaw `theme_dir = "theme"` w sekcji `[renderer]` własnego ope.toml i skorzystaj z wersji adaptera z tego repozytorium. Zmień nazwę i URL projektu. Wskaż własny vault, przygotuj własne zgody i stronę index.md. Pomiń `published_inventory`, które dotyczy wyłącznie migracji dokumentów Ludwika.

Pliki motywu i home.toml to ustawienia publicznej witryny. Zapisanie ich w repozytorium omija cykl pracy ze szkicem notatki. Sprawdź je ręcznie przed wysłaniem.
