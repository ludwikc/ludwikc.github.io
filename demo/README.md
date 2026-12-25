# Open Publishing Engine demo

Run the commands in [the project README](../README.md) from the checkout root. The landing template uses the canonical home URL. The other pages share the project name, logo and documentation theme. Use the configured directory URLs.

The six source snippets in theme/examples.js are intentionally public, hand-selected teaching examples. They include the synthetic comment used to demonstrate removal. Never create this script from a real vault. The landing page preloads local fonts and warms a cache of six public articles. Each tab replays the source and reveals the corresponding public article, block by block. Keep source blocks separated by blank lines. An editorial comment uses its own block. The animation can be skipped or replayed and respects reduced motion. No model or microphone runs in the browser.

The [optional stdio example](../vendor/ope/examples/agent_server.py) demonstrates local draft and preflight calls. It does not publish or read the vault. The [agent guide](vault/AgentSetup.md) includes setup and a test command.

The search dialog reads the generated search index. The integration test checks example consistency and scans every emitted file for the private note and unused attachment markers.

## Assets

The OPE mark and garden drawing are original. The unchanged [Obsidian mark](https://obsidian.md/images/obsidian-logo-gradient.svg) identifies the optional vault integration. OPE is an independent project.

The [MIT notice](../vendor/ope/LICENSES/Zensical-MIT.txt) comes from `zensical-0.1.6.dist-info/licenses/LICENSE.md` and `zensical_ui-0.0.45.dist-info/licenses/LICENSE`. Both files are identical. The deployed stylesheet includes the notice. This demo disables the optional generator label in zensical.toml.

Geist and Instrument Serif are served locally from Fontsource Latin WOFF2 distributions. SIL Open Font License texts for [Geist](../vendor/ope/LICENSES/geist.txt) and [Instrument Serif](../vendor/ope/LICENSES/instrument-serif.txt) are also included in the deployed stylesheet.

## Solo examples

The assistant switcher changes a fictional chat, the selected four-file Markdown example and the prompt text. The demo has no account connection or write access. Copying is local. The ZIP is assembled in the browser from the reviewed examples in theme/starter.js. Every sample is a draft created with compose_draft. The progress control changes only the preview, never publication metadata.

The OpenAI, Claude and Ollama marks identify the selected products. Source paths are icons/openai.svg, icons/claude-color.svg and icons/ollama.svg in @lobehub/icons-static-svg 1.107.0 ([LobeHub](https://github.com/lobehub/lobe-icons), [MIT notice](../vendor/ope/LICENSES/LobeHub-MIT.txt), also in the stylesheet). Brand rights remain with their respective owners. The landscape, animation, template and styles are original.
