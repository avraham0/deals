import html
import json
from dataclasses import asdict
from datetime import UTC, datetime
from importlib.resources import files
from zoneinfo import ZoneInfo

from deals.model import Deal

_TZ = ZoneInfo("Europe/Amsterdam")


def render_page(deals: list[Deal], updated_at: datetime) -> str:
    template = files("deals").joinpath("template.html").read_text(encoding="utf-8")
    stamp = updated_at.astimezone(_TZ).strftime("%a %-d %b %H:%M")
    payload = json.dumps([asdict(d) for d in deals], ensure_ascii=False).replace("<", "\\u003c")
    return (
        template.replace("__BUILT_AT__", html.escape(updated_at.astimezone(UTC).isoformat()))
        .replace("__UPDATED_AT__", html.escape(stamp))
        .replace("__DEALS_JSON__", payload)
    )
