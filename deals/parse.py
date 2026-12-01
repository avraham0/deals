import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from deals.discount import effective_discount
from deals.model import Deal

BASE_URL = "https://www.supermarktaanbiedingen.com"
_PRICE = re.compile(r"\d+(?:\.\d+)?")


def parse_price(text: str) -> float | None:
    cleaned = text.replace("€", "").replace(",", ".").strip()
    return float(cleaned) if _PRICE.fullmatch(cleaned) else None


def _text(card, selector: str) -> str:
    el = card.select_one(selector)
    return el.get_text(" ", strip=True) if el else ""


def parse_chain_page(html: str, chain: str) -> list[Deal]:
    deals: dict[str, Deal] = {}
    seen: set[tuple] = set()
    for card in BeautifulSoup(html, "html.parser").select('li[id^="product-"]'):
        link = card.select_one("a.product-title[href]")
        if link is None:
            continue
        url = urljoin(BASE_URL, link["href"])
        if url in deals:
            continue
        prijs = _text(card, "span.card_prijs")
        detail = _text(card, "p.card_text")
        price = parse_price(prijs)
        old_price = parse_price(_text(card, "span.card_prijs-oud"))
        parts = [prijs if price is None else "", detail]
        deal_text = " · ".join(dict.fromkeys(p for p in parts if p))
        key = (_text(card, "h3.card_title"), detail, deal_text, old_price, price)
        if key in seen:
            continue
        seen.add(key)
        img = card.select_one("img.card_productimage[src]")
        deals[url] = Deal(
            chain=chain,
            name=_text(card, "h3.card_title"),
            detail=detail,
            deal_text=deal_text,
            old_price=old_price,
            price=price,
            url=url,
            image=img["src"] if img else None,
            discount=effective_discount(deal_text, old_price, price),
        )
    return list(deals.values())
