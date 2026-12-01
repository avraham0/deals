import json
import re
from dataclasses import fields
from datetime import UTC, datetime

from deals.model import Deal
from deals.render import render_page

NOW = datetime(2026, 12, 1, 5, 2, tzinfo=UTC)


def deal(name: str = "Penne") -> Deal:
    return Deal("Lidl", name, "500 g", "", 1.83, 0.99, "https://x/penne", None, 0.46)


def embedded(page: str) -> list[dict]:
    m = re.search(r'<script id="deals" type="application/json">(.*?)</script>', page, re.S)
    return json.loads(m.group(1))


def test_updated_at_in_amsterdam_time():
    assert "updated Tue 1 Dec 06:02" in render_page([deal()], NOW)


def test_script_closing_name_round_trips():
    page = render_page([deal("Evil </script><b>x")], NOW)
    assert embedded(page)[0]["name"] == "Evil </script><b>x"
    assert "</script><b>" not in page


def test_json_keys_match_deal_fields():
    assert set(embedded(render_page([deal()], NOW))[0]) == {f.name for f in fields(Deal)}
