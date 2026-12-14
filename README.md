# Life Hacker

## Praktyczne scenariusze przejmowania władzy nad światem

Książka dokumentująca drogę Lifehackera. 

Własność intelektualna: Ludwik C. Siadlak & Hackerzy.pl

---

## Jak to działa (ludwikc.net)

- Treść: katalog `ludwikc-pov/` (Markdown, edytowalny w Obsidianie). Ścieżka pliku = adres strony, np. `ludwikc-pov/spoecznosc/silnaglowa.md` → `ludwikc.net/spoecznosc/silnaglowa/`.
- Silnik: [Zensical](https://zensical.org) (następca Material for MkDocs), konfiguracja w `mkdocs.yml`, menu w sekcji `nav`.
- Build i publikacja: GitHub Actions (`.github/workflows/docs.yml`) przy każdym pushu na `main` buduje stronę i publikuje ją na GitHub Pages (źródło Pages: GitHub Actions). Domena `ludwikc.net` ustawiona w Settings → Pages, DNS w DreamHost.
- Blog: wpisy w `ludwikc-pov/blog/posts/` (wymagane `date` we front matter; adres z pola `slug`).
- **Każdy plik `.md` w `ludwikc-pov/` jest publikowany** (Zensical nie ma szkiców jak mkdocs-publisher). Strony spoza `nav` nie są w menu, ale są dostępne pod swoim adresem.
- **Repo jest publiczne.** Wszystko tutaj (także w historii) widzi każdy. Nie wrzucaj prywatnych notatek, kluczy API ani danych innych osób.
- Podgląd lokalny: `pip install -r .github/workflows/requirements.txt && zensical serve`
