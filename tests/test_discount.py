import pytest
from pytest import approx

from deals.discount import effective_discount


@pytest.mark.parametrize(
    "text, expected",
    [
        ("25% korting", 0.25),
        ("1+1 gratis", 0.5),
        ("1+1 GRATIS", 0.5),
        ("2+1 gratis", 1 / 3),
        ("3+2 gratis", 0.4),
        ("2e halve prijs", 0.25),
    ],
)
def test_deal_text(text, expected):
    assert effective_discount(text, None, None) == approx(expected)


def test_old_and_new_price():
    assert effective_discount("", 1.83, 0.99) == approx(1 - 0.99 / 1.83)


@pytest.mark.parametrize("old, new", [(1.00, 1.00), (0.90, 1.00)])
def test_old_price_not_above_new_is_unknown(old, new):
    assert effective_discount("", old, new) is None


@pytest.mark.parametrize("text", ["2 voor 5.50", "voor 1.49Vers uit onze oven", "€1 korting"])
def test_unknown_deal_text(text):
    assert effective_discount(text, None, None) is None


def test_deal_text_beats_prices():
    assert effective_discount("1+1 gratis", 2.0, 1.9) == 0.5
