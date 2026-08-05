# Writing EasyManim with an LLM

EasyManim is new, so no model has it in training data. Left alone, a model
writes what it *has* seen — raw Manim, or timid text-and-rectangle scenes.
Three mechanisms fix that, in increasing order of automation.

## 1. Paste the card

```bash
easy prompt              # ~3.5k-token Markdown API card
easy prompt --json       # same content, structured
```

Works with any assistant, free or paid: ChatGPT, Gemini, Claude, a local
model. The committed [`llms.txt`](https://github.com/ankushbisht01/EasyManim/blob/main/llms.txt)
is the same card if you'd rather link than run.

## 2. Install it where agents already look

```bash
easy agent                          # writes AGENTS.md
easy agent CLAUDE.md GEMINI.md      # or any set of context files
```

Coding agents read these files automatically at session start, so the API is
in context without anyone pasting anything. The card is written between
markers, so re-running refreshes it in place and leaves your own notes alone.
**Re-run after registering new plugins** — the card regenerates from the live
registry, so your custom elements get documented too.

## 3. Let the agent discover the tools itself

```bash
pip install "easymanim[mcp]"
easy mcp                 # stdio MCP server
```

Register it with any MCP-capable client (Claude Code, Cursor, Gemini CLI). The
agent then finds four tools on its own:

| Tool | Purpose |
|---|---|
| `api_card` | The full API, generated live — call before writing code |
| `check_scene` | Validate without rendering; structured issues with `did_you_mean` |
| `plan_scene` | Action-by-action timings, to review pacing pre-render |
| `scaffold_plugin` | Template for a new element when nothing fits |

Example client registration:

```json
{
  "mcpServers": {
    "easymanim": { "command": "easy", "args": ["mcp"] }
  }
}
```

## The loop that actually produces good video

Generation quality comes from iteration, not from one perfect prompt:

1. **Generate** with the card in context.
2. **`easy check --json`** — structured errors, including spelling
   suggestions for hallucinated verbs. Feed failures straight back.
3. **`easy storyboard`** — one PNG per beat. A multimodal model can look at
   its own frames and catch "this is a wall of text" the way a human would.
4. **`easy plan`** — verify pacing before paying for a render.
5. **`easy render`** once.

With narration audio, `self.sync("words.json")` pins every `beat(say=...)` to
real word timestamps, so the model never does clock arithmetic.

## Why the verb list stays small

A model writes better code against **20 verbs it can hold in working memory**
than 200 it must search. So EasyManim's grammar is deliberately closed —
introduce, relate, transform, emphasize, conclude — because film grammar *is*
closed, no matter the subject.

Domains differ in nouns, not verbs. That is why unfamiliar domains go through
[`diagram`](extending.md) (nodes + edges as data) rather than new verbs, and
why genuinely new nouns arrive as [plugins](extending.md) that the card then
documents automatically. Growing the verb list to cover every domain would
just rebuild Manim — with worse documentation.
