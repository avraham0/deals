import re
import tomllib
from functools import cache
from importlib.resources import files


@cache
def _keywords() -> tuple[tuple[str, ...], tuple[str, ...]]:
    data = tomllib.loads(files("deals").joinpath("keywords.toml").read_text(encoding="utf-8"))
    return tuple(data["include"]), tuple(data["exclude"])


def is_shelf_stable(name: str, detail: str) -> bool:
    text = " " + re.sub(r"[^\w]+", " ", f"{name} {detail}".lower()) + " "
    include, exclude = _keywords()
    return any(k in text for k in include) and not any(k in text for k in exclude)
