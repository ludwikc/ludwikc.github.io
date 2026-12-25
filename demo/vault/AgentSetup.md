---
publish: true
slug: agent-setup
---
# Connect your agent

A chat is a good place to think. Save the ideas you want to keep as local Markdown files. Use ChatGPT, Claude or a local model. The site’s provider buttons are previews. No account is connected and no vault is synced by this demo.

## Try a solo project

Copy this request into the assistant of your choice.

> I’m writing four field guides, one every Friday. The first is out. Draft a public progress note, a private writing routine and a list of future topics. Return separate Markdown files with WikiLinks between private notes. Keep the public note self-contained. Set publish to false in every draft.

Save each draft in your notes folder using any editor. If you use Obsidian, follow the [[Guide#Obsidian integration|vault setup instructions]]. For automatic filing you need a separate agent or client with permission to write to your chosen folders. The OPE example server only returns Markdown and checks publication markers.

Use Projects for outcomes with a deadline, Areas for routines, Resources for reusable material and Archives for finished work. This is the PARA method. You can also use your own folder names.

For public accountability, review a single progress note and explicitly opt it in when ready. The [[Agents|example progress page]] shows what readers could see. Keep private details out of its text and links. Review any linked attachments too.

For fully local work, use a local model in a local client and keep all files on your machine. Cloud assistants receive the text you give them. Keeping the resulting notes private does not undo that.

## Connect over MCP

The Model Context Protocol (MCP) lets an AI client call tools. This project includes a small local example server. Your client can ask `draft_note` for Markdown or ask `check_note` to check its publication marker. Both operate in memory. The server has no tool for reading the vault, saving files, approving a revision or publishing a site.

From the OPE checkout, run the following to install the example in its own environment and test it with a real MCP client.

```sh
uv venv .venv-mcp --python 3.12
uv pip install --python .venv-mcp/bin/python . 'mcp==1.30.0'
.venv-mcp/bin/python examples/check_agent_server.py
```

In a client that supports local stdio servers, use the absolute path to the Python executable as the command and the script as its argument. Replace both example paths with your checkout location.

```json
{
  "mcpServers": {
    "ope-drafts": {
      "command": "/path/to/ope/.venv-mcp/bin/python",
      "args": ["/path/to/ope/examples/agent_server.py"]
    }
  }
}
```

You can also use the [[CLI|JSON command line]] or call Python directly.

## Use the Python API

An agent can draft a note in memory. The host decides whether to approve the exact revision.

```python
from ope.agent import compose_draft, check_draft

note = compose_draft(title="Seeds", body="An idea")
result = check_draft(note, ancestor_denied=False)
print(result.as_dict())
```

A new draft returns `{"allowed": false, "reason": "opted_out"}`. That is a successful draft.

## Approval belongs to the host

Pass only the title and body to the drafting tool. The host controls the folder policy and authorization. A note that asks the agent to approve itself gets no special treatment.

For a vault where an agent can write files, set `approvals = "approved.json"` in the publication section of ope.toml. Keep this file outside the vault and outside the agent’s write permissions. Use an object mapping vault-relative paths to the SHA-256 digest of each reviewed file, including referenced attachments. Hash the original bytes. An empty object denies every revision. A changed file needs a new digest.

The [[CLI|command line]] accepts JSON from standard input. No model or network call is required.
