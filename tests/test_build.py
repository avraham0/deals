from datetime import UTC, datetime
from pathlib import Path

import pytest
import requests

from deals.build import CHAINS, build, fetch
from deals.shelf import is_shelf_stable

FIXTURES = Path(__file__).parent / "fixtures"
NOW = datetime(2026, 12, 1, 5, 0, tzinfo=UTC)


def fixture_fetch(slug: str) -> str:
    return (FIXTURES / f"{slug}.html").read_text(encoding="utf-8")


def test_build_writes_shelf_stable_page(tmp_path):
    deals = build(fixture_fetch, tmp_path, NOW)
    assert (tmp_path / "index.html").exists()
    assert any(d.chain == "Lidl" and d.name == "GRAND ITALIA Penne tradizionali" for d in deals)
    assert all(is_shelf_stable(d.name, d.detail) for d in deals)
    assert {d.chain for d in deals} == set(CHAINS.values())


def test_build_includes_dirk(tmp_path):
    deals = build(fixture_fetch, tmp_path, NOW)
    assert any(d.chain == "Dirk" and d.name == "Aquafresh tandpasta" for d in deals)


def test_empty_chain_fails_without_writing(tmp_path):
    def fetch(slug: str) -> str:
        return "<html></html>" if slug == "jumbo" else fixture_fetch(slug)

    with pytest.raises(RuntimeError, match="Jumbo: 0 deals"):
        build(fetch, tmp_path, NOW)
    assert not (tmp_path / "index.html").exists()


@pytest.mark.parametrize(
    "fragment",
    ["pyjama", "snijbonen", "gelpennen", "varkenshaas", "kruidenboter", "soepballetjes", "taugé", "pastakazen", "jamón"],
)
def test_fixture_build_drops_non_shelf_items(tmp_path, fragment):
    deals = build(fixture_fetch, tmp_path, NOW)
    assert not [d.name for d in deals if fragment in f"{d.name} {d.detail}".lower()]


def test_unnamed_deals_fail_build(tmp_path):
    def fetch(slug: str) -> str:
        return fixture_fetch(slug).replace("card_title", "renamed_title")

    with pytest.raises(RuntimeError, match="empty name"):
        build(fetch, tmp_path, NOW)
    assert not (tmp_path / "index.html").exists()


def test_ah_without_any_discount_fails_build(tmp_path):
    def fetch(slug: str) -> str:
        html = fixture_fetch(slug)
        return html.replace("card_text", "x_text").replace("card_prijs", "x_prijs") if slug == "albert_heijn" else html

    with pytest.raises(RuntimeError, match="AH: no known discounts"):
        build(fetch, tmp_path, NOW)


def response(status: int) -> requests.Response:
    r = requests.Response()
    r.status_code = status
    r._content = b"<html>ok</html>"
    r.url = "https://example.test"
    return r


def fake_get(*statuses: int):
    queue = list(statuses)
    calls = []

    def get(url, **kwargs):
        calls.append(url)
        return response(queue.pop(0))

    return get, calls


def test_fetch_retries_refused_request_then_succeeds():
    get, calls = fake_get(403, 403, 200)
    sleeps = []
    assert fetch("lidl", get=get, sleep=sleeps.append) == "<html>ok</html>"
    assert len(calls) == 3
    assert sleeps == [60, 60]


def test_fetch_gives_up_after_three_attempts():
    get, calls = fake_get(403, 403, 403)
    with pytest.raises(requests.HTTPError):
        fetch("lidl", get=get, sleep=lambda s: None)
    assert len(calls) == 3


def test_fetch_does_not_retry_not_found():
    get, calls = fake_get(404)
    with pytest.raises(requests.HTTPError):
        fetch("lidl", get=get, sleep=lambda s: None)
    assert len(calls) == 1
