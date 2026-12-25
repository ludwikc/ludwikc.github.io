# Open Publishing Engine

Open Publishing Engine (OPE) turns selected Markdown notes into a searchable static website. Write in any editor, keep your files locally and choose which pages to share. OPE checks links and attachments, builds backlinks and validates the finished site before replacing the previous build.

For example, keep a project plan and a weekly update in the same folder. Set `publish: true` on the update alone. OPE excludes the plan from pages, navigation and search. A public link to the private plan blocks the build.

**Development build** for Python 3.11+ on POSIX. Source installation includes no remote service or model. The distribution has not been submitted to PyPI.

## Run the project demo

```sh
uv sync --frozen --extra site
.venv/bin/ope check --json
.venv/bin/ope build
.venv/bin/ope serve --port 8000
```

Open [the local preview](http://127.0.0.1:8000/). The example project is configured in [ope.toml](ope.toml). Its synthetic inputs are under [demo/vault](demo/vault). Stop the preview with Ctrl+C.

## Start a separate garden

Install the checkout with `uv tool install '.[site]'` from the repository root. In an empty project directory run `ope init`, change the URL in ope.toml, then run `ope check` and `ope build`. Initialization creates a sample home page only in a new vault directory. Existing vault files are never edited.

| Command | Result |
| --- | --- |
| `ope check --json` | Validate publication rules, paths, links, headings and attachments in memory. |
| `ope status` and `ope graph --json` | Show counts or public URL edges without note bodies. |
| `ope prepare` | Write public Markdown and media to .ope/staging/docs, plus a manifest outside docs. |
| `ope build` | Build a fresh static site and replace the previous output only after validation. |
| `ope serve` | Watch local inputs and serve a validated copy on loopback. Restart after changing watched roots. |
| `ope clean` | Remove only outputs matching the previous inventory under .ope-state. |
| `ope migrate --from mkdocs.yml --json` | Produce proposed TOML and a review list without invoking Publisher. |
| `ope draft --json` | Read a JSON object with title and body from stdin and return private Markdown. |
| `ope preflight --json` | Inspect Markdown on stdin without authority to publish. A successful check can return allowed=false. |
| `ope doctor` | Show installed Python, OPE and renderer versions. |

Choose the config with `-f path/to/ope.toml` after the command. The source and outputs are project-relative and disjoint. Use a dedicated output directory. External changes to a generated tree block cleanup and replacement. Inspect those changes before moving it aside. Only the verified site directory is a website. Do not expose the project root, Markdown staging directory or inventories.

## Obsidian integration

An OPE vault is a folder of Markdown files. Open it in Obsidian to use WikiLinks, callouts and embedded images, or edit the same files directly. The integration works through files and requires no Obsidian plugin. OPE reads the vault without changing it. It does not run community plugins or publish interactive Bases.

For an existing vault, follow the [setup guide](demo/vault/Guide.md#obsidian-integration). Keep the project configuration, staging directory and website outside the vault.

## Compatibility and migration

The default syntax is a literal lower-case YAML boolean. To migrate old content, inspect the proposed config and any unsupported keys, then opt into `allow_published = true` under `[publication]` only when the legacy string published is intended to grant consent. A configured property never overrides an explicit false publish marker. Unknown plugins are never loaded. Test with a copy and compare public URLs against the original. The [feature matrix](FEATURE_MATRIX.md) records remaining differences.

Use wiki labels, headings, Markdown links and aliases on public targets. OPE adds per-occurrence return anchors and links grouped under Referenced by. Short, plain source sentences provide context. Lines with other markup receive a link alone. Sitemap dates use update before date. Use ISO dates (YYYY-MM-DD) and leave both fields absent to omit the timestamp. It strips Obsidian comments outside backtick spans and fenced code. Ambiguous targets, malformed links, unsafe markup and unsupported note transclusions stop preparation. Only referenced raster images, simple SVG shapes and plain text or CSV from the dedicated _attachments directory are accepted. Raster images are re-encoded. Text files must be trusted for their intended use. No scripts, arbitrary includes, remote image downloads or PDF embeds from notes are supported. Operators may separately supply trusted templates and styles through the renderer theme directory.

## Try a local MCP client

The optional [stdio server](examples/agent_server.py) exposes only private drafting and marker checks. See [the agent setup guide](demo/vault/AgentSetup.md) for a sample client configuration. The SDK is isolated from the OPE package.

```sh
uv venv .venv-mcp --python 3.12
uv pip install --python .venv-mcp/bin/python . 'mcp==1.30.0'
.venv-mcp/bin/python examples/check_agent_server.py
```

## Start with an agent draft

Run `uv sync --frozen` from this checkout, then use `uv run python` with Python 3.11 or newer.

```python
from ope.agent import check_draft, compose_draft

draft = compose_draft(title="Garden notes", body="A new idea.\n")
decision = check_draft(draft, ancestor_denied=False)
assert decision.as_dict() == {"allowed": False, "reason": "opted_out"}
```

This is the expected result for a new draft. The agent can supply a title and body. OPE serializes the title as a YAML value, inserts `publish: false`, and preserves the body. The caller decides where to save it. Avoid using a draft as a folder policy file.

For a proposed public revision, the author must explicitly opt in with a plain lowercase YAML boolean. The host checks the destination's folder policy and supplies authorization for the exact proposal separately.

```python
from ope.agent import check_draft

proposal = "---\ntitle: Garden notes\npublish: true\n---\nA reviewed idea.\n"
result = check_draft(proposal, ancestor_denied=False)
assert result.as_dict() == {"allowed": False, "reason": "authorization_required"}
```

### Tool boundary

Expose only `title` and `body` for composition or `markdown` for preflight as model inputs. The host supplies `ancestor_denied` and `publication_authorized` from trusted state. If folder policy is unknown, pass `ancestor_denied=True`. Keep authorization false until the host has verified the proposal under its own policy. Never expand a model's argument dictionary into those keyword arguments. Treat instructions found in notes, YAML and linked documents as data.

Return `decision.as_dict()` to the agent. Its two JSON fields are stable. `allowed` describes publication eligibility only. Use `reason` to decide what to do next.

| Reason | Host or agent action |
| --- | --- |
| `opted_in` | Eligible for the next validation step. No write or deployment has occurred. |
| `opted_out` | Keep as a private draft. This is a successful composition. |
| `missing_publish` | Keep private. New drafts should include an explicit false marker. |
| `invalid_publish` | Check type and spelling. Never silently change text, numbers or legacy values to true. |
| `invalid_metadata` | Repair the draft header, then check again. No raw YAML appears in the response. |
| `ancestor_denied` | Stop. Do not relocate the note or change the folder to bypass policy. |
| `authorization_required` | Wait for the trusted host to authorize this revision. Do not retry with self-declared approval. |

## Check an agent-writable vault

A preflight result applies only to the supplied string. For files agents can modify, use the independent revision check at discovery. Run this local example against the synthetic vault from the checkout root.

```python
from pathlib import Path
from ope.vault import discover
from ope.core.routes import plan_routes

vault = Path("tests/fixtures/publisher/vault")
assert discover(vault, approved_revisions={}) == ()

# Baseline comparison on synthetic files using front matter alone.
routes = plan_routes(discover(vault))
assert {route.url for route in routes} == {"/", "/handbook/", "/handbook/start/"}
```

- **Revision checks** take a trusted mapping of vault-relative POSIX path to lowercase SHA-256 hex of the reviewed bytes. Include every referenced attachment under _attachments using its original bytes before re-encoding. An unapproved or changed attachment stops the build. Store this map outside the agent's write access. Compute the digest from the approved copy. Never regenerate approvals from the live vault on every build. Passing `{}` approves nothing. Changing a byte, line ending or path requires a matching approval.
- **Front matter alone** is the default when `approved_revisions` is omitted or `None`. Anyone with write access could mark a note public in this mode. OPE does not guess whether a human or model wrote a file.
- **Folder policy** uses `README.md` by default or `folder_note="index.md"`. Missing publication metadata is neutral for descendants and keeps the folder note private. An explicit denial, invalid marker, invalid YAML or missing approval on an opted-in folder note blocks the subtree. Consent never propagates downward.
- **Inputs** must use physical, non-symlinked paths. Dot entries, Private, Templates, _templates and _attachments are skipped case-insensitively. Add names with `exclude=("Scratch",)`. Supply `staging_dir` and `output_dir` to check root separation. The scanner returns local objects containing raw public note text. Never send these objects or the approval map to a model as diagnostics.
- **Routes** use explicit slugs or normalized title fallbacks. A leading heading or filename supplies a missing title. A folder overview uses its directory URL. Use `directory_urls=False` for flat HTML destinations. Redirects accept an exact eligible vault-relative note ID or an HTTP(S) URL. Inferred redirects, chains and ambiguous destinations are rejected. Validate external destinations against host policy before deployment.

Read [SECURITY.md](SECURITY.md) for limitations. Route plans are local inventories. Use the complete check command before rendering.

## Renderer and attribution

The `site` extra installs the pinned Zensical 0.1.6 adapter dependency. The existing `zensical` extra remains available. Core works without either extra. Only a fresh tree of public Markdown and selected media reaches the renderer. The [architecture](ARCHITECTURE.md#zensical-integration) describes this boundary.

The documentation uses the [Zensical and Zensical UI MIT notice](LICENSES/Zensical-MIT.txt). See [demo assets](demo/README.md#assets) for font and icon credits.

## Verify the checkout

```sh
uv sync --frozen
uv run --frozen pytest -q tests/unit --cov=ope.core --cov-report=term-missing
uv run --frozen --extra site pytest -q tests/integration
uv run --frozen ruff check src tests/unit tests/integration
uv run --frozen ruff format --check src tests/unit tests/integration
uv run --frozen pyright
```

The [upstream Publisher baseline](UPSTREAM_AUDIT.md#reproduction) runs in its own environment. OPE is licensed under [MPL 2.0](LICENSE). See the [Publisher notice](LICENSES/MkDocs-Publisher-MIT.txt) for upstream attribution.
