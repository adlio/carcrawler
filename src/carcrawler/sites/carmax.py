from __future__ import annotations

import re
from typing import Any

from bs4 import Tag

from ..html import all_, attr, first, parse_html, text
from ..models import ExtractionError, ExtractionResult

CARD_SELECTOR = '[data-id][data-clickprops]'
RESULTS_CONTAINER_SELECTOR = '.listing-container'


def parse_click_props(raw: str) -> dict[str, str]:
    result: dict[str, str] = {}
    for pair in raw.split(','):
        if ':' not in pair:
            continue
        key, value = pair.split(':', 1)
        key = key.strip()
        value = value.strip()
        if key:
            result[key] = value
    return result


def parse_title(title: str) -> dict[str, Any]:
    match = re.match(r'^(\d{4})\s+(\S+)\s+(\S+)\s*(.*)?$', title)
    if not match:
        return {"year": None, "make": None, "model": None, "trim": None}
    trim = (match.group(4) or '').strip() or None
    return {
        "year": int(match.group(1)),
        "make": match.group(2),
        "model": match.group(3),
        "trim": trim,
    }


def _extract_location(card: Tag) -> str | None:
    availability = text(first(card, '.kmx-car-tile__availability'))
    if availability:
        return availability
    spans = [text(node) or '' for node in all_(card, '.kmx-car-tile__location-info span')]
    joined = ''.join(spans).strip()
    return joined or None


def extract_listing(card: Tag) -> dict[str, Any] | None:
    stock_number = attr(card, 'data-id')
    if not stock_number:
        return None
    title_link = first(card, '.kmx-car-tile__make-model-link')
    title = text(first(card, 'h3')) or text(title_link) or ''
    if not title:
        return None

    props = parse_click_props(attr(card, 'data-clickprops') or '')
    parsed = parse_title(title)
    trim_attr = attr(first(card, '[aria-label^="Trim:"]'), 'aria-label')
    trim = re.sub(r'^Trim:\s*', '', trim_attr) if trim_attr else parsed['trim']
    location = _extract_location(card)
    shipping_match = re.search(r'\$[\d,]+\s*Shipping', location or '')

    return {
        "stockNumber": stock_number,
        "title": title,
        "year": parsed['year'],
        "make": parsed['make'],
        "model": parsed['model'],
        "trim": trim,
        "price": text(first(card, '.kmx-car-tile__price')),
        "priceNumeric": int(props['Price']) if props.get('Price', '').isdigit() else None,
        "mileage": text(first(card, '[aria-label$="miles"]')) or text(first(card, '.kmx-car-tile__mileage')),
        "link": attr(title_link, 'href') or attr(first(card, f'a[href="/car/{stock_number}"]'), 'href'),
        "imageUrl": attr(first(card, '[role="group"] img[alt], .kmx-car-tile__image-gallery img'), 'src'),
        "location": location,
        "shippingCost": shipping_match.group(0) if shipping_match else None,
        "monthlyEstimate": text(first(card, '[aria-label*="per month"], .kmx-car-tile__monthly-payment')),
        "isReserved": props.get('Reserved') == 'true',
        "isComingSoon": props.get('Coming Soon') == 'true',
        "isMarkedDown": props.get('Marked Down') == 'true',
    }


def extract_all_listings(html: str) -> ExtractionResult[dict[str, Any]]:
    soup = parse_html(html)
    container = first(soup, RESULTS_CONTAINER_SELECTOR) or soup
    result: ExtractionResult[dict[str, Any]] = ExtractionResult()
    for index, card in enumerate(all_(container, CARD_SELECTOR)):
        try:
            item = extract_listing(card)
            if item:
                result.items.append(item)
            else:
                result.errors.append(ExtractionError(index, CARD_SELECTOR, 'Missing stock number or title'))
        except Exception as exc:
            result.errors.append(ExtractionError(index, CARD_SELECTOR, str(exc)))
    return result


def matches(url: str) -> bool:
    return bool(re.search(r'carmax\.com\/cars(\/|$|\?)', url))


def extract_vin_from_html(html: str) -> str | None:
    for pattern in [
        r'aria-label="VIN[:\s]+([A-HJ-NPR-Z0-9]{17})"',
        r'class="tombstone-vin[^"]*"[^>]*>[\s\S]*?<span[^>]*>VIN</span>\s*<span[^>]*>([A-HJ-NPR-Z0-9]{17})</span>',
        r'VIN[\s\S]*?([A-HJ-NPR-Z0-9]{17})',
    ]:
        match = re.search(pattern, html, re.I)
        if match:
            return match.group(1)
    return None


def parse_specs_api(categories: list[dict[str, Any]]) -> list[dict[str, str]]:
    specs: list[dict[str, str]] = []
    for category in categories:
        for spec in category.get('specifications', []):
            if spec.get('displayValue'):
                specs.append({"label": spec['displayName'], "value": spec['displayValue']})
    return specs


def parse_image_manifest(data: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {
            "name": item.get('name'),
            "type": item.get('type'),
            "category": item.get('metadata', {}).get('category'),
            "thumbnailUrl": item.get('thumbnailUrl'),
            "fullSizeUrl": item.get('fullSizeUrl'),
        }
        for item in data.get('items', [])
        if item.get('type') == 'image'
    ]


def parse_features(hotspots: list[dict[str, Any]]) -> list[str]:
    return [item['title'] for item in hotspots if item.get('hotspotType') == 'Feature']
