from __future__ import annotations

import re
from typing import Any

from bs4 import Tag

from ..html import all_, attr, first, parse_html, text
from ..models import ExtractionError, ExtractionResult

RESULTS_CONTAINER_SELECTOR = '[data-testid="TileGrid"]'
CPO_CONTAINER_SELECTOR = '#LcertSearchInventory'
CPO_TILE_SELECTOR = '[data-testid="LCertInventoryTile"]'
VIN_FROM_ARIA = re.compile(r'^([A-HJ-NPR-Z0-9]{17})-compare')
VIN_FROM_HEART_ID = re.compile(r'inv-([A-HJ-NPR-Z0-9]{17})-')
VIN_FROM_SETVIN = re.compile(r'setVin\]=([A-HJ-NPR-Z0-9]{17})')


def extract_vin(card: Tag) -> str | None:
    compare_input = first(card, 'input[aria-label$="-compare-vehicle-toggle"]')
    if compare_input:
        match = VIN_FROM_ARIA.search(attr(compare_input, 'aria-label') or '')
        if match:
            return match.group(1)
    heart = first(card, '[data-testid="DGSaveHeart"]')
    match = VIN_FROM_HEART_ID.search(attr(heart, 'id') or '')
    return match.group(1) if match else None


def extract_listing(card: Tag) -> dict[str, Any] | None:
    vin = extract_vin(card)
    if not vin:
        return None
    title = text(first(card, '[data-testid="VehicleTileNameBase"]')) or ''
    if not title:
        return None
    status_text = (text(first(card, '[data-testid="StatusMatchBase"]')) or '').lower()
    return {
        "vin": vin,
        "title": title,
        "price": text(first(card, '[data-testid="PriceBase"]')),
        "dealer": text(first(card, '[data-testid="DealerBase"]')),
        "tags": text(first(card, '[data-testid="VehicleTagsBase"]')),
        "isMonogram": 'monogram' in status_text,
        "imageUrl": attr(first(card, '[data-testid="JellyCarouselBase"] img'), 'src'),
    }


def extract_all_listings(html: str) -> ExtractionResult[dict[str, Any]]:
    soup = parse_html(html)
    container = first(soup, RESULTS_CONTAINER_SELECTOR)
    result: ExtractionResult[dict[str, Any]] = ExtractionResult()
    if not container:
        return result
    for index, card in enumerate(list(container.children)):
        if not isinstance(card, Tag):
            continue
        try:
            item = extract_listing(card)
            if item:
                result.items.append(item)
            else:
                result.errors.append(ExtractionError(index, RESULTS_CONTAINER_SELECTOR, 'Missing VIN or title'))
        except Exception as exc:
            result.errors.append(ExtractionError(index, RESULTS_CONTAINER_SELECTOR, str(exc)))
    return result


def matches(url: str) -> bool:
    return bool(re.search(r'lexus\.com\/(search-inventory|lcertified\/search-inventory)(\/|$|\?)', url))


def parse_vehicle_data(data: Any) -> dict[str, Any] | None:
    if not isinstance(data, dict) or not isinstance(data.get('vin'), str) or not isinstance(data.get('name'), str):
        return None
    return {
        "vin": data['vin'],
        "name": data['name'],
        "marketingSeries": data.get('marketingSeries', ''),
        "year": data.get('year', ''),
        "model": data.get('model', ''),
        "trim": {"value": (data.get('trim') or {}).get('value', ''), "code": (data.get('trim') or {}).get('code', '')} if isinstance(data.get('trim'), dict) else None,
        "stockNum": data.get('stockNum'),
        "mileage": data.get('mileage') if isinstance(data.get('mileage'), int) else None,
        "description": data.get('description'),
        "isElectric": bool(data.get('isElectric', False)),
        "isPreSold": bool(data.get('isPreSold', False)),
        "isSmartPath": bool(data.get('isSmartPath', False)),
        "engine": {"value": (data.get('engine') or {}).get('value', ''), "code": (data.get('engine') or {}).get('code', '')} if isinstance(data.get('engine'), dict) else None,
        "fuelType": {"code": (data.get('fuelType') or {}).get('code', ''), "value": (data.get('fuelType') or {}).get('value', '')} if isinstance(data.get('fuelType'), dict) else None,
        "drivetrain": {"value": (data.get('drivetrain') or {}).get('value', ''), "code": (data.get('drivetrain') or {}).get('code', '')} if isinstance(data.get('drivetrain'), dict) else None,
        "baseMsrp": data.get('baseMsrp') if isinstance(data.get('baseMsrp'), int) else None,
        "msrp": data.get('msrp') if isinstance(data.get('msrp'), int) else None,
        "price": data.get('price') if isinstance(data.get('price'), int) else None,
        "priceData": data.get('priceData') if isinstance(data.get('priceData'), dict) else None,
        "dealer": data.get('dealer') if isinstance(data.get('dealer'), dict) else None,
        "extColor": {"value": (data.get('extColor') or {}).get('value', ''), "label": (data.get('extColor') or {}).get('label', ''), "hex": (data.get('extColor') or {}).get('hex'), "code": (data.get('extColor') or {}).get('code', ''), "colorFamilies": (data.get('extColor') or {}).get('colorFamilies', []) if isinstance((data.get('extColor') or {}).get('colorFamilies'), list) else []} if isinstance(data.get('extColor'), dict) else None,
        "intColor": {"value": (data.get('intColor') or {}).get('value', ''), "label": (data.get('intColor') or {}).get('label', ''), "code": (data.get('intColor') or {}).get('code', '')} if isinstance(data.get('intColor'), dict) else None,
        "jelly": data.get('jelly') if isinstance(data.get('jelly'), dict) else None,
        "estMpg": data.get('estMpg'),
        "modelData": data.get('modelData') if isinstance(data.get('modelData'), dict) else None,
        "category": data.get('category') if isinstance(data.get('category'), list) else [],
        "inventoryStatus": data.get('inventoryStatus'),
        "href": data['href'] if isinstance(data.get('href'), str) else False,
        "vdpUrl": data.get('vdpUrl'),
        "options": [item for item in data.get('options', []) if isinstance(item, dict) and item.get('optionCd')] if isinstance(data.get('options'), list) else [],
    }


def extract_cpo_listing(card: Tag) -> dict[str, Any] | None:
    detail_link = first(card, '[data-testid="LexusButton"]')
    href = attr(detail_link, 'href') or ''
    vin_match = VIN_FROM_SETVIN.search(href)
    if not vin_match:
        return None
    vin = vin_match.group(1)
    title_el = None
    mileage_text = ''
    price_text = ''
    dealer = None
    for el in all_(card, '[data-testid="Typography"]'):
        value = text(el) or ''
        if re.match(r'^\d{4}\s+', value):
            title_el = el
        elif re.match(r'^[\d,]+\s+MILES$', value, re.I):
            mileage_text = value
        elif value.startswith('$') or first(el, '[data-testid="DisclaimerTrigger"]'):
            price_text = value
        else:
            dealer = value or None
    title_text = text(title_el) or ''
    if not title_text:
        return None
    year_match = re.match(r'^(\d{4})\s+', title_text)
    model_trim_text = text(first(title_el, 'span')) if title_el else None
    model_trim_match = re.match(r'^(\S+\s+\S+?)(?:\s+(.+))?$', model_trim_text or '')
    mileage_match = re.match(r'^(\d+)\s+MILES$', mileage_text.replace(',', ''), re.I)
    price_match = re.search(r'\$(\d+)', price_text.replace(',', ''))
    return {
        "vin": vin,
        "year": int(year_match.group(1)) if year_match else None,
        "model": model_trim_match.group(1) if model_trim_match else (model_trim_text or None),
        "trim": model_trim_match.group(2) if model_trim_match else None,
        "mileage": int(mileage_match.group(1)) if mileage_match else None,
        "price": int(price_match.group(1)) if price_match else None,
        "dealer": dealer,
        "detailUrl": href or None,
        "imageUrl": attr(first(card, 'img'), 'src'),
    }


def extract_all_cpo_listings(html: str) -> ExtractionResult[dict[str, Any]]:
    soup = parse_html(html)
    container = first(soup, CPO_CONTAINER_SELECTOR)
    result: ExtractionResult[dict[str, Any]] = ExtractionResult()
    if not container:
        return result
    cards = all_(container, CPO_TILE_SELECTOR)
    for index, card in enumerate(cards):
        try:
            item = extract_cpo_listing(card)
            if item:
                result.items.append(item)
            else:
                result.errors.append(ExtractionError(index, CPO_TILE_SELECTOR, 'Missing VIN or title'))
        except Exception as exc:
            result.errors.append(ExtractionError(index, CPO_TILE_SELECTOR, str(exc)))
    return result
