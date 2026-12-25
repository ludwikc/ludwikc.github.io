---
publish: true
title: Command reference
slug: cli
---
# Command reference

Use these commands from the directory containing ope.toml. Pass `--json` for machine-readable output on every command except serve.

| Command | What it does |
| --- | --- |
| `ope init` | Create a configuration and a sample vault only if the vault is absent. |
| `ope doctor` | Check the active Python, OPE and renderer versions. |
| `ope check` | Validate publication decisions, routes, links and selected assets. |
| `ope status` | Count public pages, redirects, links and assets. |
| `ope graph` | List public URLs and the edges between them. |
| `ope prepare` | Generate Markdown and a manifest without rendering. |
| `ope serve` | Watch local changes on loopback. Use --port to select a port. |
| `ope build` | Render and validate a candidate website. |
| `ope clean` | Remove only unchanged outputs owned by OPE. |
| `ope migrate --from mkdocs.yml` | Propose TOML and flag settings that need review. |
| `ope draft` | Read a JSON title and body from stdin to create a private draft. |
| `ope preflight` | Read Markdown from stdin and return a publication decision. |

## Automation

```sh
printf '%s' '{"title":"Idea","body":"One thought"}' | ope draft | ope preflight --json
```

An exit code of zero means the command ran. Check the allowed field separately. See [[AgentSetup|agent authorization]] and the [[Guide|setup guide]].
