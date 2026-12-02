from pathlib import Path

import pytest
from pytest import approx

from deals.parse import parse_chain_page, parse_price

FIXTURES = Path(__file__).parent / "fixtures"


def load(slug: str) -> str:
    return (FIXTURES / f"{slug}.html").read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "text, expected",
    [("0.99", 0.99), (" 1,83 ", 1.83), ("€2.50", 2.5), ("\xa0", None), ("", None), ("1+1 gratis", None)],
)
def test_parse_price(text, expected):
    assert parse_price(text) == expected


def test_ah_one_plus_one():
    deals = {d.name: d for d in parse_chain_page(load("albert_heijn"), "AH")}
    d = deals["AH Mandarijnen net 1 kilo"]
    assert "1+1 gratis" in d.deal_text
    assert d.discount == 0.5
    assert d.chain == "AH"
    assert d.image.endswith("/1433710.webp")
    assert d.url == "https://www.supermarktaanbiedingen.com/aanbieding/ah-mandarijnen-net-1-kilo-1-1-gratis"


def test_lidl_old_and_new_price():
    deals = {d.name: d for d in parse_chain_page(load("lidl"), "Lidl")}
    d = deals["GRAND ITALIA Penne tradizionali"]
    assert d.old_price == 1.83
    assert d.price == 0.99
    assert d.discount == approx(1 - 0.99 / 1.83)


@pytest.mark.parametrize(
    "slug, minimum",
    [("albert_heijn", 50), ("jumbo", 50), ("vomar", 50), ("aldi", 50), ("lidl", 50), ("spar", 20), ("dirk", 10)],
)
def test_fixture_parses_unique_deals(slug, minimum):
    deals = parse_chain_page(load(slug), slug)
    assert len(deals) >= minimum
    assert len({d.url for d in deals}) == len(deals)


CARD = (
    '<li id="product-x"><div class="card ah"><a class="product-title" href="/aanbieding/x">'
    '<h3 class="card_title">X</h3><p class="card_text">1+1 gratis</p>'
    '<span class="card_prijs">1+1 gratis</span></a></div></li>'
)


def test_duplicate_card_parsed_once():
    assert len(parse_chain_page(f"<ul>{CARD}{CARD}</ul>", "AH")) == 1


def test_same_product_under_two_urls_parsed_once():
    deals = parse_chain_page(load("lidl"), "Lidl")
    assert sum(d.name == "GRAND ITALIA Penne tradizionali" for d in deals) == 1
