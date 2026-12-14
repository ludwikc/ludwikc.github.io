# Life Hacker

## Praktyczne scenariusze przejmowania władzy nad światem

Książka dokumentująca drogę Lifehackera. 

Własność intelektualna: Ludwik C. Siadlak & Hackerzy.pl

---

## Jak to działa (ludwikc.net)

- Treść: katalog `ludwikc-pov/` (notatki z Obsidiana, Markdown).
- Build: GitHub Actions (`.github/workflows/mkdocs-publish.yml`) przy każdym pushu na `main` buduje stronę MkDocs Material + mkdocs-publisher i wypycha ją na gałąź `gh-pages`.
- Hosting: GitHub Pages z gałęzi `gh-pages`, domena `ludwikc.net` (plik `ludwikc-pov/CNAME`, DNS w DreamHost).
- Publikacja strony: tylko pliki z `publish: published` (lub `"true"`) we front matter. Brak pola = szkic, nie trafia na stronę.
- **Uwaga:** repo jest publiczne. Szkice i wszystko inne w repo (też w historii) są widoczne dla każdego. Nie wrzucaj tu prywatnych notatek, kluczy API ani danych innych osób.
- Lokalny podgląd: `pip install -r .github/workflows/requirements.txt && mkdocs serve`
