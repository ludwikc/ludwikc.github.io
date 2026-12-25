# ludwikc.net / pov

Ludwik C. Siadlak & Hackerzy.pl. This public site runs on the bundled Open Publishing Engine with Zensical 0.1.7.

- [Instrukcja budowania strony głównej i trzy szablony](docs/strona-glowna.md)
- [Przebieg migracji](docs/migracja.md)
- [Dokumenty źródłowe](ludwikc-pov/)
- [Ustawienia strony głównej](home.toml)

Use uv and Make on macOS or Linux. Run `make serve` for the local preview or `make build` for verified output in public/. GitHub Actions runs `make pages` on a clean checkout after a push to main. It deploys only pages/ and retains CNAME.

The site uses one OPE snapshot and one renderer pass. The published inventory identifies exact pre-migration public files, including one PNG. It is not a general approval mechanism. New notes require explicit publication and a human-reviewed SHA-256 entry in revisions.json. Keep private drafts outside this public repository.
