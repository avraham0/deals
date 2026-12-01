import sys
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import requests

from deals.model import Deal
from deals.parse import BASE_URL, parse_chain_page
from deals.render import render_page
from deals.shelf import is_shelf_stable

CHAINS = {
    "albert_heijn": "AH",
    "jumbo": "Jumbo",
    "spar": "Spar",
    "vomar": "Vomar",
    "aldi": "Aldi",
    "lidl": "Lidl",
}
_ALWAYS_DISCOUNTED = ("AH", "Jumbo")
_USER_AGENT = "Mozilla/5.0 (compatible; grocery-deals/1.0)"


def fetch(slug: str) -> str:
    response = requests.get(f"{BASE_URL}/aanbiedingen/{slug}", headers={"User-Agent": _USER_AGENT}, timeout=30)
    response.raise_for_status()
    return response.text


def build(fetch: Callable[[str], str], out_dir: Path, now: datetime) -> list[Deal]:
    all_deals: list[Deal] = []
    for slug, label in CHAINS.items():
        parsed = parse_chain_page(fetch(slug), label)
        if not parsed:
            raise RuntimeError(f"{label}: 0 deals parsed")
        if any(not d.name for d in parsed):
            raise RuntimeError(f"{label}: deal with empty name parsed")
        if label in _ALWAYS_DISCOUNTED and all(d.discount is None for d in parsed):
            raise RuntimeError(f"{label}: no known discounts parsed")
        all_deals.extend(parsed)
    deals = [d for d in all_deals if is_shelf_stable(d.name, d.detail)]
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "index.html").write_text(render_page(deals, now), encoding="utf-8")
    return deals


def main() -> int:
    out_dir = Path(sys.argv[1] if len(sys.argv) > 1 else "site")
    deals = build(fetch, out_dir, datetime.now(UTC))
    print(f"{len(deals)} shelf-stable deals written to {out_dir / 'index.html'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
