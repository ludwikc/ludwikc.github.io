---
publish: true
title: Getting started
slug: guide
---
# Getting started

Open Publishing Engine (OPE) turns a folder of Markdown files into a searchable website. We built this documentation with OPE. Open [[WikiLinks|Evergreen notes]] and follow a link to see how its URL and backlinks work.

## Install from source

Use uv and Python 3.11 or newer on macOS or Linux. Run these commands from the OPE checkout.

```sh
uv tool install '.[site]'
mkdir my-garden
cd my-garden
ope init
```

The development build is installed from source. It is not on PyPI. The new project includes a welcome note and an ope.toml file. Set your site URL before deploying.

## Select a note

Use any text editor to save a file named Seeds.md in the new vault folder. Only the plain boolean true opts in.

```markdown
---
title: Seeds
slug: seeds
publish: true
---
# Seeds

One small idea. [[index|Back home]]
```

## Preview locally

```sh
ope check --json
ope serve
```

Open localhost on port 8000. Change the note, save and watch the page reload. A failed rebuild pauses the preview. Stop it with Ctrl+C.

## Build the site

Run `ope build`. Only the verified site directory belongs on a static host. Keep the vault and staging folders private. See the [[CLI|command reference]] for details.

## Obsidian integration

OPE reads Markdown directly from disk. You can open the sample vault folder in Obsidian and edit Seeds.md there. No plugin or account connection is required.

To try an existing vault, start with a copy in a separate project folder. Place ope.toml beside the copied folder and set the vault path to its name. For a folder called Notes, use this section in ope.toml.

```toml
[vault]
path = "Notes"
```

Keep the output and staging directories outside Notes. Review existing publication markers before building. Use a public index.md as the home page and mark each page you want to share with `publish: true`. Links must resolve to other public pages. Place referenced images in _attachments.

Run `ope check` and `ope serve` to review the site locally. OPE leaves your source files alone. Obsidian settings and plugins stay in the vault.

## Move from Publisher

Run `ope migrate --from mkdocs.yml --json` on a copy of the project. Review every unsupported plugin and custom property. Enable legacy published-string handling only when you have reviewed those notes. Check links and compare URLs before replacing an existing site.

## Supported Markdown

Use [[Callouts|callouts]], inline Markdown links, [[Backlinks|backlinks]], [[Attachments|local attachments]] and [[Privacy|editorial comments]]. Enclose code examples in backticks or fenced blocks. Raw HTML, automatic script injection, embedded notes, Dataview, Bases and PDF embeds are outside this release.
