import re

_PERCENT = re.compile(r"(\d+)\s*%\s*korting", re.I)
_FREE = re.compile(r"(\d+)\s*\+\s*(\d+)\s*gratis", re.I)
_SECOND_HALF = re.compile(r"2e\s+halve\s+prijs", re.I)


def effective_discount(deal_text: str, old_price: float | None, price: float | None) -> float | None:
    if m := _PERCENT.search(deal_text):
        return int(m.group(1)) / 100
    if m := _FREE.search(deal_text):
        paid, free = int(m.group(1)), int(m.group(2))
        return free / (paid + free)
    if _SECOND_HALF.search(deal_text):
        return 0.25
    if old_price and price is not None and old_price > price:
        return 1 - price / old_price
    return None
