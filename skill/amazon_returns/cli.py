"""Tiny entry points for the heredoc orchestrator.

Each function takes plain dict/JSON input and returns a JSON-serializable dict.
The heredoc only needs 3-5 lines to invoke one — all the logic lives here.
"""
import json
import sys
from pathlib import Path

from .common import ensure_real_tab, page_info
from .search import search_orders, pick_match
from .flow import process_return
from .pdf import build_pdf


def _print_result(d: dict) -> None:
    sys.stdout.write("__RESULT__" + json.dumps(d, default=str) + "\n")
    sys.stdout.flush()


def run_search(queries: list[str], hint: str | None = None) -> dict:
    """Run a search with cascading queries. Returns the picked match + full results."""
    ensure_real_tab()
    found = search_orders(queries)
    match = pick_match(found, hint=hint)
    out = {"picked": match, **found}
    _print_result(out)
    return out


def run_return(
    return_url: str,
    item_name: str,
    session_dir: str,
    index: int = 0,
    dry_run: bool = False,
) -> dict:
    """Run a single return. Writes result JSON + QR PNG under session_dir/."""
    ensure_real_tab()
    session_path = Path(session_dir)
    session_path.mkdir(parents=True, exist_ok=True)
    qr_path = str(session_path / f"qr_{index:02d}.png")
    result_path = session_path / f"result_{index:02d}.json"

    result = process_return(
        return_url=return_url,
        item_name=item_name,
        qr_output_path=qr_path,
        dry_run=dry_run,
    )
    result_path.write_text(json.dumps(result, indent=2, default=str))
    _print_result({"result_path": str(result_path), **result})
    return result


def run_build_pdf(session_dir: str, output_pdf: str) -> dict:
    """Read all result_*.json in session_dir and build the PDF bundle."""
    session_path = Path(session_dir)
    results = []
    for p in sorted(session_path.glob("result_*.json")):
        results.append(json.loads(p.read_text()))
    if not results:
        out = {"pdf_path": None, "error": f"No result_*.json files under {session_dir}"}
        _print_result(out)
        return out
    pdf_path = build_pdf(results, output_pdf)
    out = {"pdf_path": pdf_path, "items": len(results)}
    _print_result(out)
    return out
