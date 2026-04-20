# Amazon Returns — browser-harness edition

Token-efficient Amazon returns skill. The full return flow (navigate → select reason → pick free shipping option → confirm → extract QR) lives in Python and runs with no LLM in the loop. The model is only engaged for intake (identifying items from your photos) and recovery (reading a screenshot if something fails).

## Layout

```
skill/
├── SKILL.md                 # The skill Claude reads to orchestrate a run
├── README.md                # This file
├── amazon_returns/          # Python package (pure selectors, no LLM loops)
│   ├── common.py            # Shared helpers + USER CONFIG for dropoff prefs
│   ├── search.py            # Search Amazon order history
│   ├── flow.py              # The single-item return state machine + USER CONFIG for the free-method whitelist
│   ├── pdf.py               # ReportLab PDF bundler
│   └── cli.py               # Thin entry points for heredoc invocation
```

## One-time setup

1. [Install `uv`](https://docs.astral.sh/uv/getting-started/installation/).
2. Install [browser-harness](https://github.com/browser-use/browser-harness) as a uv tool, with reportlab:
   ```bash
   cd /path/to/browser-harness
   uv tool install --reinstall -e . --with reportlab
   ```
3. Enable CDP on Chrome:
   - Open `chrome://inspect/#remote-debugging`
   - Tick the remote-debugging checkbox (sticky per profile)
   - Click **Allow** if prompted
4. Log into Amazon in Chrome.

Verify:

```bash
browser-harness <<'PY'
from helpers import page_info, ensure_real_tab
ensure_real_tab()
print(page_info())
PY
```

## Usage

Ask Claude: *"I need to return these"* + attach a photo. The orchestrator in `SKILL.md` takes over from there.

Manual invocation (for debugging):

```bash
PYTHONPATH="/absolute/path/to/this/skill" browser-harness <<'PY'
from amazon_returns.cli import run_search
run_search(queries=["DCD1007", "DeWalt hammer drill"], hint="DeWalt drill")
PY
```

Look for the `__RESULT__{...}` line in the output — that's the structured payload.

## Personalization

Two small config blocks, both clearly marked `# === USER CONFIG ===`:

- `amazon_returns/common.py` — preferred UPS Store address substring + preferred Whole Foods location substring. Leave empty to accept Amazon's defaults.
- `amazon_returns/flow.py` — the ordered whitelist of free shipping methods. Default works for most US users.

## Extending / debugging

- Amazon's DOM changes → update the selectors in `flow.py`. Prefer:
  1. Stable attributes (`data-*`, `name*="..."`, `id*="..."`)
  2. Visible text matching (`click_by_text("button", "Continue")`)
  3. Coordinate clicks (`click_coords_of("selector")`) only when DOM click misfires
- Each step in `flow.py` takes a screenshot on failure, saved under `/tmp/amazon-returns-debug/`. Read it to see exactly what Amazon showed.
- Run `process_return(..., dry_run=True)` to walk the whole flow without clicking the final confirm. Great for validating selector changes.
