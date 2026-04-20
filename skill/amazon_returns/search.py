"""Search Amazon order history and extract matching orders."""
import json
import re

from .common import (
    ORDERS_URL, assert_ready_for_amazon, debug_screenshot, fail,
    new_tab, goto, wait, wait_for_load, js, wait_for_selector,
    type_text, press_key, page_info,
)


def _open_orders_page() -> None:
    info = page_info()
    if "your-orders" not in info.get("url", "") and "order-history" not in info.get("url", ""):
        new_tab(ORDERS_URL)
    else:
        goto(ORDERS_URL)
    wait_for_load(timeout=20)
    wait(2)
    assert_ready_for_amazon()


def _submit_search(query: str) -> None:
    """Type into the orders search box and submit. Uses the field-tested pattern
    from the original skill: focus → select-all → type → click Search button."""
    ok = js(f"""
    (() => {{
      const box = document.querySelector('#searchOrdersInput, input[name="orderFilter"], input[type="search"][placeholder*="order" i]');
      if (!box) return false;
      box.focus();
      box.select();
      return true;
    }})()
    """)
    if not ok:
        raise fail("Could not find the order-history search box.", "no_search_box")

    # Clear any existing text then type via CDP input (fires real key events).
    press_key("Backspace")
    wait(0.1)
    type_text(query)
    wait(0.3)

    clicked = js("""
    (() => {
      const btns = Array.from(document.querySelectorAll('input[type="submit"], button, [role="button"]'));
      for (const b of btns) {
        const label = (b.value || b.innerText || b.getAttribute('aria-label') || '').trim().toLowerCase();
        if (label.includes('search orders') || label === 'search' || label.includes('search order')) {
          b.click();
          return true;
        }
      }
      return false;
    })()
    """)
    if not clicked:
        # Fallback: press Enter on the input
        press_key("Enter")
    wait_for_load(timeout=20)
    wait(2)


def _extract_results() -> list[dict]:
    """Pull order cards off the results page.

    Amazon's order-search results use `.a-fixed-left-grid-inner` containers,
    each with a 'View order details' anchor that has `orderID=...` in its href.
    There's no direct 'Return or replace items' link on the search page — we
    construct the return URL from the order ID instead.
    """
    return js(r"""
    (() => {
      const details = Array.from(document.querySelectorAll('a'))
        .filter(a => (a.innerText || '').trim().toLowerCase() === 'view order details');
      const seen = new Set();
      const out = [];
      for (const a of details) {
        const idm = a.href.match(/orderID=([0-9A-Z-]+)/i);
        if (!idm) continue;
        const order_id = idm[1];
        if (seen.has(order_id)) continue;
        seen.add(order_id);

        // Walk up to a container that has the product image + "Ordered on" text
        let card = a;
        for (let i = 0; i < 10 && card; i++) {
          card = card.parentElement;
          if (card && card.querySelector('img') && (card.innerText || '').includes('Ordered on')) break;
        }
        if (!card) card = a.parentElement;

        // Product titles: links to /dp/ or /gp/product/
        const titleLinks = Array.from(card.querySelectorAll('a'))
          .filter(x => /\/dp\/|\/gp\/product\//.test(x.href || '') && (x.innerText || '').trim().length > 10);
        const titles = [...new Set(titleLinks.map(x => x.innerText.trim()))];

        const txt = card.innerText || '';
        const dateM = txt.match(/Ordered on\s+([A-Za-z]+ \d+,?\s*\d{0,4})/);
        const totM = txt.match(/\$[\d,]+\.\d{2}/);

        // Direct return URL — this is the same href used by Amazon's own
        // "Return or replace items" button on the order detail page.
        const return_url = `https://www.amazon.com/spr/returns/cart?orderId=${order_id}`;

        out.push({
          order_id,
          return_url,
          order_detail_url: a.href,
          product_titles: titles,
          order_date: dateM ? dateM[1] : null,
          total: totM ? totM[0] : null,
        });
      }
      return out;
    })()
    """) or []


def search_orders(queries: list[str], max_per_query: int = 5) -> dict:
    """Search Amazon order history for each query in sequence. Returns the first
    query that yields results (most specific first), or all-empty if none do.

    Returns:
        {
          "query_used": str | None,
          "queries_tried": list[str],
          "results": list[dict],      # order cards
          "debug_screenshot": str,
        }
    """
    _open_orders_page()
    tried = []
    last_results = []
    for q in queries:
        tried.append(q)
        _submit_search(q)
        results = _extract_results()[:max_per_query]
        if results:
            return {
                "query_used": q,
                "queries_tried": tried,
                "results": results,
                "debug_screenshot": debug_screenshot(f"search_found_{q}"),
            }
        last_results = results
    return {
        "query_used": None,
        "queries_tried": tried,
        "results": last_results,
        "debug_screenshot": debug_screenshot("search_empty"),
    }


def pick_match(search_result: dict, hint: str | None = None) -> dict | None:
    """From a search_orders() payload, pick the best-matching order card.

    Strategy: exact token overlap against product_titles if a hint is given;
    otherwise return the first result (Amazon orders are most-recent-first).
    """
    results = search_result.get("results") or []
    if not results:
        return None
    if not hint:
        return results[0]
    needle_tokens = {t.lower() for t in re.findall(r"[A-Za-z0-9]+", hint) if len(t) > 2}
    best, best_score = None, -1
    for r in results:
        tokens = set()
        for title in r.get("product_titles") or []:
            tokens.update(t.lower() for t in re.findall(r"[A-Za-z0-9]+", title) if len(t) > 2)
        score = len(needle_tokens & tokens)
        if score > best_score:
            best, best_score = r, score
    return best
