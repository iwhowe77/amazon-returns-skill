# amazon-returns-skill

A Claude skill that batches Amazon returns end-to-end: you send photos of the items, Claude finds the orders, picks the only-free-options return flow, and produces a single PDF of QR codes you can walk into a UPS Store with.

Built on top of [browser-use/browser-harness](https://github.com/browser-use/browser-harness) — the return flow is encoded in ~700 lines of Python, not in an LLM loop. First run pays the tax of writing the selectors; every run after that is ~500 tokens of JSON result per item instead of 30+ screenshot rounds.

## What this repo gives you

- **`skill/`** — the installable skill. Drop this into `~/.claude/skills/amazon-returns/` and Claude will orchestrate bulk returns.
- **[`configure.md`](configure.md)** — a prompt you can paste into Claude Code that installs the skill, personalizes it to your preferences, and walks you through a first test return.

## Quick start

1. Install [browser-harness](https://github.com/browser-use/browser-harness) first — follow its `install.md`.
2. Open Claude Code in any directory.
3. Paste the contents of [`configure.md`](configure.md) into Claude.
4. Answer its questions (preferred UPS Store location, preferred Whole Foods, etc).
5. Send Claude a photo of the items you want to return.

## Why browser-harness (not screenshot-driven agents)

Screenshot-driven browser agents pay token cost every click: read the page, reason about it, click, read it again. A bulk return flow costs 30–60 read/act cycles per item, and the UI knowledge is re-derived from scratch every run.

Browser-harness flips that: the agent writes what's missing *once*, into the harness itself, and every future run runs that code directly. UI knowledge amortizes into `flow.py` instead of into an ever-growing transcript. One heredoc invocation ≈ one return. The LLM is only engaged for intake (identifying items from photos) and recovery (reading a screenshot if a selector breaks).

## How to personalize

Two small config blocks in the skill, both clearly marked `# === USER CONFIG ===`:

- `skill/amazon_returns/common.py` — preferred UPS Store address + preferred Whole Foods location (substring match; leave empty to accept Amazon's defaults).
- `skill/amazon_returns/flow.py` — ordered whitelist of free shipping methods.

The [`configure.md`](configure.md) prompt handles all of this for you — the hand-edit path is only for power users.

## License

MIT.
