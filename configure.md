# Configure the amazon-returns skill for me

Paste the prompt below into **Claude Code** (or any agent with shell + file access). It installs the skill, personalizes it to your preferences, and runs a first test return.

---

```
I want to install the amazon-returns skill from https://github.com/sharkky9/amazon-returns-skill and personalize it for me.

Please do the following, in order, asking me only the questions I can't answer for you:

1. **Check prerequisites.**
   - Verify `uv` is installed (`uv --version`). If not, tell me to install it from https://docs.astral.sh/uv/getting-started/installation/ and stop.
   - Verify `browser-harness` is on my PATH (`which browser-harness`). If not, clone https://github.com/browser-use/browser-harness into `~/Documents/Github/browser-harness`, then `cd` there and run `uv tool install --reinstall -e . --with reportlab`. Read its `install.md` first if anything fails.
   - Verify Chrome is running with CDP enabled by running:
     ```
     browser-harness <<'PY'
     from helpers import page_info, ensure_real_tab
     ensure_real_tab()
     print(page_info())
     PY
     ```
     If it errors, walk me through ticking the remote-debugging checkbox at `chrome://inspect/#remote-debugging` and clicking Allow.

2. **Clone this repo** to `~/Documents/Github/amazon-returns-skill` if it isn't already there:
   `git clone https://github.com/sharkky9/amazon-returns-skill.git ~/Documents/Github/amazon-returns-skill`

3. **Install the skill into my Claude skills directory.**
   - Copy `~/Documents/Github/amazon-returns-skill/skill/` to `~/.claude/skills/amazon-returns/` (a symlink is fine and preferred — `ln -s ~/Documents/Github/amazon-returns-skill/skill ~/.claude/skills/amazon-returns`).

4. **Personalize the two USER CONFIG blocks.** Ask me:
   - "What's your preferred UPS Store address, or a substring that would match it (e.g. a street name or city)? Or leave empty to accept Amazon's default."
   - "What's your preferred Whole Foods region or neighborhood (substring match)? Or leave empty to accept Amazon's default."
   - "Do you want to change the default free-method whitelist order? (defaults: The UPS Store → UPS Store Dropoff → Whole Foods → Amazon Stores → Staples). Yes/no."

   Then edit:
   - `~/.claude/skills/amazon-returns/amazon_returns/common.py` — set `DROPOFF_DEFAULT` and `WHOLE_FOODS_LOCATION_HINT` to my answers.
   - `~/.claude/skills/amazon-returns/amazon_returns/flow.py` — only if I said yes to reordering the whitelist.

5. **Verify Amazon login.**
   Ask me to log into Amazon in Chrome if I'm not already. Confirm by running:
   ```
   browser-harness <<'PY'
   new_tab("https://www.amazon.com/gp/your-account/order-history")
   import time; time.sleep(2)
   print(page_info())
   PY
   ```
   The URL in the output should NOT redirect to a sign-in page.

6. **Do a dry run** to validate the selectors still match Amazon's current DOM.
   Ask me to name any item I bought recently (doesn't matter which — we won't actually return it). Run the search, then call `run_return(..., dry_run=True)` on the picked order. Read the screenshot from the final step and confirm with me that the flow reached the "Confirm return" button cleanly.

7. **Report back** with:
   - Install path of the skill
   - Which USER CONFIG values I chose
   - Whether the dry run succeeded
   - A one-line "you're ready — next time you want to return stuff, just send me a photo" note.

Constraints you must respect:
- Never select a paid shipping option. The Python enforces this; don't override.
- Never submit a real return during configuration. Dry run only.
- If you hit a selector failure during the dry run, read the screenshot, update `flow.py` in this repo (not just in `~/.claude/skills/`), and retry. The fix should live in the repo so future users benefit.
- When you're done, ask me if I want to open a PR upstream with any flow.py fixes you made.
```

---

## What to expect

- First-time install (including browser-harness): ~5 minutes.
- If you already have browser-harness: ~1 minute.
- The agent asks 2–3 personalization questions. Everything else is automatic.

## Next time

After install, just open Claude Code and send a photo: *"I need to return these."* The skill takes over. Output is a single PDF under `~/.claude/skills/amazon-returns/output/<timestamp>/returns-bundle.pdf` — take it to any UPS Store.
