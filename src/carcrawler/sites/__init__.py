from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable

from . import autotrader, carmax, carvana, dealer, lexus, toyota

Parser = Callable[[str], Any]

SITE_PARSERS: dict[str, Parser] = {
    "carmax": carmax.extract_all_listings,
    "carvana": carvana.extract_all_listings,
    "toyota": toyota.extract_all_listings,
    "lexus": lexus.extract_all_listings,
    "lexus-cpo": lexus.extract_all_cpo_listings,
    "autotrader": autotrader.extract_all_listings,
    "dealer": dealer.extract_all_listings,
}


def parse_fixture(site: str, path: str) -> dict[str, Any]:
    parser = SITE_PARSERS[site]
    html = Path(path).read_text()
    result = parser(html)
    return {
        "site": site,
        "items": result.items,
        "errors": [error.__dict__ for error in result.errors],
    }


def dump_json(data: Any) -> str:
    return json.dumps(data, indent=2, sort_keys=True)
