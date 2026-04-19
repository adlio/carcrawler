from __future__ import annotations

from typing import Any, Callable

from .sites import autotrader, carmax, carvana, dealer, lexus, toyota

LIVE_EXTRACTORS: dict[str, Callable[[str], Any]] = {
    'carmax': carmax.extract_all_listings,
    'carvana': carvana.extract_all_listings,
    'toyota': toyota.extract_all_listings,
    'lexus': lexus.extract_all_listings,
    'autotrader': autotrader.extract_all_listings,
    'dealer': dealer.extract_all_listings,
}


def crawl_url(site: str, url: str) -> dict[str, Any]:
    try:
        from botasaurus.browser import browser
    except Exception as exc:  # pragma: no cover
        raise RuntimeError("Botasaurus is not installed. Install with: pip install -e .[live]") from exc

    extractor = LIVE_EXTRACTORS[site]

    @browser(headless=True)
    def _crawl(driver, data):  # pragma: no cover
        driver.get(data['url'])
        html = driver.page_source
        result = extractor(html)
        return {
            'site': data['site'],
            'url': data['url'],
            'items': result.items,
            'errors': [error.__dict__ for error in result.errors],
        }

    output = _crawl({"site": site, "url": url})
    if isinstance(output, list):
        return output[0]
    return output
