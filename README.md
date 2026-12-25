# Life Hacker

## Praktyczne scenariusze przejmowania władzy nad światem

Książka dokumentująca drogę Lifehackera. 

Własność intelektualna: Ludwik C. Siadlak & Hackerzy.pl

---

## ludwikc.net · Open Publishing Engine

Run `make build` on macOS or Linux with uv and Make. Use `make serve` to preview
the [OPE demo](demo/README.md) at http://127.0.0.1:8000/. The standalone demo
excludes the legacy blog. The bundled local OPE 0.1.0.dev0 adapter in vendor/ope
uses Zensical 0.1.7. Its licenses and source notices accompany the package.

A push to main runs GitHub Actions and deploys the contents of pages/ to GitHub
Pages. Run `make pages` from a fresh checkout with full history to reproduce it.
The OPE homepage replaces the old root. To retain 31 existing URLs, package_pages.py
renders only the public snapshot at 4eb64b2 separately and combines its routes,
assets and search entries with the demo. Edits to ludwikc-pov do not go live.
To retire a page, also remove it from this snapshot packaging process and check
the search index, links and sitemap. Do not edit the generated public/ tree.

The repository is public. Keep personal notes and drafts outside Git.
Only reviewed demo files with explicit boolean consent and matching SHA-256
entries in demo/revisions.json should be added. Protect both the workflow and
revision map from unreviewed changes. Never regenerate approvals on push.
