from datetime import UTC, datetime
from pathlib import Path

import pytest

from deals.build import CHAINS, build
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


def test_empty_chain_fails_without_writing(tmp_path):
    def fetch(slug: str) -> str:
        return "<html></html>" if slug == "jumbo" else fixture_fetch(slug)

    with pytest.raises(RuntimeError, match="Jumbo: 0 deals"):
        build(fetch, tmp_path, NOW)
    assert not (tmp_path / "index.html").exists()
