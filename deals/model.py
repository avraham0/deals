from dataclasses import dataclass


@dataclass(frozen=True)
class Deal:
    chain: str
    name: str
    detail: str
    deal_text: str
    old_price: float | None
    price: float | None
    url: str
    image: str | None
    discount: float | None
