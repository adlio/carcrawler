from __future__ import annotations

import json
import re
from typing import Any

from bs4 import BeautifulSoup, Tag

from ..html import all_, attr, first, parse_html, text
from ..models import ExtractionError, ExtractionResult

DealerPlatform = str


def parse_vehicle_title(value: str) -> dict[str, Any]:
    cleaned = re.sub(r'^(new|used|certified)\s+', '', value.strip(), flags=re.I)
    match = re.match(r'^(\d{4})\s+([\w-]+)\s+(\S+)(?:\s+(.+))?$', cleaned)
    if not match:
        return {}
    return {
        "year": int(match.group(1)),
        "make": match.group(2),
        "model": match.group(3),
        "trim": match.group(4) or None,
    }


def extract_cards(root: Tag, selector: str, extract_fn):
    result: ExtractionResult[dict[str, Any]] = ExtractionResult()
    for index, card in enumerate(all_(root, selector)):
        try:
            item = extract_fn(card)
            if item:
                result.items.append(item)
        except Exception as exc:
            result.errors.append(ExtractionError(index, selector, str(exc)))
    return result


def detect_platform(html: str) -> DealerPlatform | None:
    soup = parse_html(html)
    if first(soup, 'script[src*="dealeron.js"]') or soup.find(id='dealeron_tagging_data'):
        return 'dealeron'
    if first(soup, '[src*="cdn-ds.com"], [href*="cdn-ds.com"]'):
        return 'dealerfire'
    if first(soup, '[src*="dealerinspire.com"], [href*="dealerinspire.com"]'):
        return 'dealerinspire'
    if first(soup, '[src*="teamvelocityportal.com"]'):
        return 'team-velocity'
    return None


def _dealerfire_get_highlight(card: Tag, label: str) -> str | None:
    for item in all_(card, '.vehicle-highlights__additional-item'):
        label_el = first(item, '.vehicle-highlights__additional-label')
        if text(label_el) == label or attr(item, 'data-original-title') == label:
            return text(first(item, '.vehicle-highlights__additional-value'))
    return None


def _dealerfire_get_color(card: Tag, kind: str) -> str | None:
    for node in all_(card, '.vehicle-highlights__color[data-content]'):
        content = attr(node, 'data-content') or ''
        prefix = f'{kind}:'
        if content.startswith(prefix):
            value = content.replace(prefix, '', 1).strip()
            return value or None
    return None


def _dealerfire_extract_vin_from_image(url: str | None) -> str | None:
    if not url:
        return None
    match = re.search(r'VAMP\d+-([A-HJ-NPR-Z0-9]{17})', url, re.I)
    return match.group(1).upper() if match else None


def dealerfire_extract_listing(card: Tag) -> dict[str, Any] | None:
    vin = attr(first(card, '[data-vin]'), 'data-vin')
    image_url = attr(first(card, 'img.vehicle-item__image, img.js-vehicle-item-image'), 'src') or attr(first(card, 'img.vehicle-item__image, img.js-vehicle-item-image'), 'data-src')
    vin = vin or _dealerfire_extract_vin_from_image(image_url)
    title = text(first(card, 'h6.vehicle-item__title, .js-vehicle-item-title')) or ''
    parsed = parse_vehicle_title(title)
    price_text = text(first(card, '.price.__final-price .price_value')) or text(first(card, '.one-price')) or ''
    stock_number = _dealerfire_get_highlight(card, 'Stock')
    mileage_text = _dealerfire_get_highlight(card, 'Mileage') or ''
    identifier = vin or stock_number or attr(card, 'data-vuid') or title
    if not identifier:
        return None
    digits = re.sub(r'[^0-9]', '', price_text)
    mileage_digits = re.sub(r'[^0-9]', '', mileage_text)
    return {
        "id": identifier,
        "title": title,
        "year": parsed.get('year'),
        "make": parsed.get('make'),
        "model": parsed.get('model'),
        "trim": parsed.get('trim'),
        "price": int(digits) if digits else None,
        "mileage": int(mileage_digits) if mileage_digits else None,
        "vin": vin,
        "stockNumber": stock_number,
        "imageUrl": image_url,
        "link": attr(first(card, 'a.js-vehicle-item-link'), 'href'),
        "exteriorColor": _dealerfire_get_color(card, 'Exterior'),
        "interiorColor": _dealerfire_get_color(card, 'Interior'),
    }


def dealerfire_extract_all(html: str) -> ExtractionResult[dict[str, Any]]:
    return extract_cards(parse_html(html), '.vehicle-item.js-vehicle-item', dealerfire_extract_listing)


def dealerinspire_extract_listing(card: Tag) -> dict[str, Any] | None:
    raw = attr(card, 'data-vehicle')
    if not raw:
        return None
    try:
        vehicle = json.loads(raw)
    except Exception:
        return None
    if not vehicle.get('vin'):
        return None
    mileage_text = text(first(card, 'li.mileage, li[data-testid="mileage"]')) or ''
    mileage_digits = re.sub(r'[^0-9]', '', mileage_text)
    return {
        "id": vehicle['vin'],
        "title": ' '.join([vehicle.get('year', ''), vehicle.get('make', ''), vehicle.get('model', ''), vehicle.get('trim', '')]).strip(),
        "year": int(vehicle['year']) if str(vehicle.get('year', '')).isdigit() else None,
        "make": vehicle.get('make') or None,
        "model": vehicle.get('model') or None,
        "trim": vehicle.get('trim') or None,
        "price": vehicle.get('price') or vehicle.get('msrp') or None,
        "mileage": int(mileage_digits) if mileage_digits else None,
        "vin": vehicle['vin'],
        "stockNumber": vehicle.get('stock') or None,
        "condition": (vehicle.get('type') or '').lower() or None,
        "imageUrl": attr(first(card, '.hit-image img'), 'src'),
        "link": attr(first(card, 'a.hit-link'), 'href'),
        "exteriorColor": vehicle.get('exterior_color') or None,
        "interiorColor": re.sub(r'^Interior:\s*', '', text(first(card, 'li[data-testid="interior-color"]')) or '').strip() or None,
    }


def dealerinspire_extract_all(html: str) -> ExtractionResult[dict[str, Any]]:
    return extract_cards(parse_html(html), '#hits > .result-wrap', dealerinspire_extract_listing)


def _dealeron_extract_from_json_ld(soup: BeautifulSoup) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for script in soup.select('script[type="application/ld+json"]'):
        try:
            data = json.loads(script.get_text())
        except Exception:
            continue
        if data.get('@type') != 'ItemList' or not isinstance(data.get('itemListElement'), list):
            continue
        for item in data['itemListElement']:
            vin = item.get('identifier')
            if not vin:
                continue
            parsed = parse_vehicle_title(item.get('name', ''))
            price = item.get('offers', {}).get('price') if isinstance(item.get('offers'), dict) else None
            items.append({
                "id": vin,
                "title": item.get('name', ''),
                "year": parsed.get('year'),
                "make": parsed.get('make'),
                "model": parsed.get('model'),
                "trim": parsed.get('trim'),
                "vin": vin,
                "imageUrl": item.get('image') or None,
                "link": item.get('url') or None,
                "price": int(str(price)) if str(price).isdigit() else None,
            })
    return items


def _dealeron_extract_from_card(card: Tag, origin: str = '') -> dict[str, Any] | None:
    vin = attr(card, 'data-vin')
    if not vin:
        return None
    year = attr(card, 'data-year')
    make = attr(card, 'data-make')
    model = attr(card, 'data-model')
    trim = attr(card, 'data-trim')
    name = attr(card, 'data-name') or ' '.join([item for item in [year, make, model, trim] if item])
    msrp = attr(card, 'data-msrp')
    price = attr(card, 'data-price')
    photo = attr(first(card, '[data-photo]'), 'data-photo')
    odometer = attr(card, 'data-dotagging-item-odometer') or ''
    return {
        "id": vin,
        "title": name,
        "year": int(year) if year and year.isdigit() else None,
        "make": make,
        "model": model,
        "trim": trim,
        "price": int(price) if price and price.isdigit() and int(price) else (int(msrp) if msrp and msrp.isdigit() else None),
        "mileage": int(re.sub(r'[^0-9]', '', odometer)) if re.sub(r'[^0-9]', '', odometer) else None,
        "vin": vin,
        "stockNumber": attr(card, 'data-stocknum'),
        "condition": attr(card, 'data-vehicletype'),
        "imageUrl": f'{origin}/{photo}' if photo and origin else (f'/{photo}' if photo else None),
        "link": attr(first(card, '.vehicle-title'), 'href'),
        "exteriorColor": attr(card, 'data-extcolor'),
        "interiorColor": attr(card, 'data-intcolor'),
        "mpgCity": int(attr(card, 'data-mpgcity')) if (attr(card, 'data-mpgcity') or '').isdigit() else None,
        "mpgHwy": int(attr(card, 'data-mpghwy')) if (attr(card, 'data-mpghwy') or '').isdigit() else None,
        "engine": attr(card, 'data-engine'),
        "fuelType": attr(card, 'data-fueltype'),
        "bodyStyle": attr(card, 'data-bodystyle'),
    }


def dealeron_extract_all(html: str, origin: str = '') -> ExtractionResult[dict[str, Any]]:
    soup = parse_html(html)
    result: ExtractionResult[dict[str, Any]] = ExtractionResult()
    by_vin = {item['vin']: item for item in _dealeron_extract_from_json_ld(soup)}
    for index, card in enumerate(all_(soup, '.vehicle-card[data-vin]')):
        try:
            item = _dealeron_extract_from_card(card, origin)
            if item and item.get('vin'):
                by_vin[item['vin']] = item
        except Exception as exc:
            result.errors.append(ExtractionError(index, '.vehicle-card[data-vin]', str(exc)))
    result.items = list(by_vin.values())
    return result


def _team_velocity_get_detail(card: Tag, label: str) -> str | None:
    labels = all_(card, '.details-item-label')
    for label_el in labels:
        if text(label_el) == label:
            sibling = label_el.find_next_sibling()
            if sibling and 'details-item-value' in (sibling.get('class') or []):
                return text(sibling)
    return None


def _team_velocity_json_ld(soup: BeautifulSoup) -> dict[str, dict[str, Any]]:
    mapping: dict[str, dict[str, Any]] = {}
    for script in soup.select('script[type="application/ld+json"]'):
        try:
            data = json.loads(script.get_text())
        except Exception:
            continue
        if data.get('@type') != 'Car':
            continue
        vin = data.get('vehicleIdentificationNumber')
        if not vin:
            continue
        mileage = data.get('mileageFromOdometer', {}).get('value') if isinstance(data.get('mileageFromOdometer'), dict) else None
        price = data.get('offers', {}).get('price') if isinstance(data.get('offers'), dict) else None
        mapping[vin] = {
            "id": vin,
            "title": data.get('name', ''),
            "vin": vin,
            "year": int(data['vehicleModelDate']) if str(data.get('vehicleModelDate', '')).isdigit() else None,
            "make": data.get('brand') or None,
            "model": data.get('model') or None,
            "price": int(str(price)) if str(price).isdigit() else None,
            "mileage": int(str(mileage)) if str(mileage).isdigit() else None,
            "imageUrl": (data.get('image') or {}).get('contentUrl') if isinstance(data.get('image'), dict) else None,
            "link": (data.get('offers') or {}).get('url') if isinstance(data.get('offers'), dict) else None,
            "condition": 'used' if 'Used' in str(data.get('itemCondition')) else 'new',
            "exteriorColor": data.get('color') or None,
            "interiorColor": data.get('vehicleInteriorColor') or None,
            "stockNumber": data.get('sku') or None,
        }
    return mapping


def _team_velocity_extract_from_card(card: Tag) -> dict[str, Any] | None:
    vin = attr(first(card, '[data-vin]'), 'data-vin')
    if not vin:
        item_id = attr(card, 'data-itemid') or ''
        tail = item_id.split('-')[-1] if item_id else ''
        if re.fullmatch(r'[A-HJ-NPR-Z0-9]{17}', tail, re.I):
            vin = tail.upper()
    title = text(first(card, 'h1.vehiclebox-title-main, .vehiclebox-title-main')) or ''
    parsed = parse_vehicle_title(title)
    msrp_text = text(first(card, '.vehiclebox-msrp')) or ''
    msrp_digits = re.sub(r'[^0-9]', '', msrp_text)
    your_price = None
    if vin:
        your_price_text = text(first(card, f'[id="{vin.lower()}-your-price"]')) or ''
        digits = re.sub(r'[^0-9]', '', your_price_text)
        your_price = int(digits) if digits else None
    identifier = vin or text(first(card, '#copy_stock')) or title
    if not identifier:
        return None
    mileage_digits = re.sub(r'[^0-9]', '', _team_velocity_get_detail(card, 'Mileage') or '')
    return {
        "id": identifier,
        "title": title,
        "year": parsed.get('year'),
        "make": parsed.get('make'),
        "model": parsed.get('model'),
        "trim": parsed.get('trim'),
        "price": your_price or (int(msrp_digits) if msrp_digits else None),
        "mileage": int(mileage_digits) if mileage_digits else None,
        "vin": vin,
        "stockNumber": text(first(card, '#copy_stock')),
        "imageUrl": attr(first(card, 'img.srp-vehiclebox-image'), 'src'),
        "link": attr(first(card, 'a[href*="/viewdetails/"]'), 'href'),
        "exteriorColor": _team_velocity_get_detail(card, 'Exterior'),
        "interiorColor": _team_velocity_get_detail(card, 'Interior'),
    }


def team_velocity_extract_all(html: str) -> ExtractionResult[dict[str, Any]]:
    soup = parse_html(html)
    result: ExtractionResult[dict[str, Any]] = ExtractionResult()
    json_ld_map = _team_velocity_json_ld(soup)
    seen: set[str] = set()
    for index, card in enumerate(all_(soup, '.clean-design-srp-card')):
        try:
            item = _team_velocity_extract_from_card(card)
            if not item:
                continue
            vin = item.get('vin')
            if vin and vin in json_ld_map:
                ld = json_ld_map[vin]
                merged = {**ld, **{k: v for k, v in item.items() if v is not None}}
                result.items.append(merged)
                seen.add(vin)
            else:
                result.items.append(item)
                if vin:
                    seen.add(vin)
        except Exception as exc:
            result.errors.append(ExtractionError(index, '.clean-design-srp-card', str(exc)))
    for vin, item in json_ld_map.items():
        if vin not in seen and item.get('title'):
            result.items.append(item)
    return result


def extract_all_listings(html: str) -> ExtractionResult[dict[str, Any]]:
    platform = detect_platform(html)
    if platform == 'dealerfire':
        return dealerfire_extract_all(html)
    if platform == 'dealerinspire':
        return dealerinspire_extract_all(html)
    if platform == 'dealeron':
        return dealeron_extract_all(html)
    if platform == 'team-velocity':
        return team_velocity_extract_all(html)
    return ExtractionResult()
