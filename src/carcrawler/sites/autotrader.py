from __future__ import annotations

import json
import re
from typing import Any

from bs4 import Tag

from ..html import all_, attr, first, parse_html, text
from ..models import ExtractionError, ExtractionResult

CARD_SELECTOR = '[data-cmp="inventoryListing"][data-qaid]'
RESULTS_CONTAINER_SELECTOR = '[data-cmp="cntnr-listings"]'


def parse_title(title: str) -> dict[str, Any]:
    match = re.match(r'^(\d{4})\s+(\S+)\s+(.+)$', title)
    if not match:
        return {"year": None, "make": None, "model": None}
    return {"year": int(match.group(1)), "make": match.group(2), "model": match.group(3).strip()}


def parse_price(value: str | None) -> int | None:
    if not value:
        return None
    digits = re.sub(r'[^0-9]', '', value)
    return int(digits) if digits else None


def extract_listing(card: Tag) -> dict[str, Any] | None:
    listing_id = attr(card, 'id')
    if not listing_id:
        return None
    title = text(first(card, 'h2[data-cmp="subheading"]')) or ''
    if not title:
        return None
    parsed = parse_title(title)
    specs = all_(card, '[data-cmp="listingSpecifications"] li')
    raw_first = text(specs[0]) if len(specs) > 0 else None
    raw_second = text(specs[1]) if len(specs) > 1 else None
    mileage_re = re.compile(r'^\d[\d,]*K?\s*mi$', re.I)
    swapped = bool(raw_first and mileage_re.match(raw_first) and not mileage_re.match(raw_second or ''))
    trim = raw_second if swapped else raw_first
    mileage = raw_first if swapped else raw_second
    footer = first(card, '[data-cmp="cntnr-listing-footer"]')
    return {
        "listingId": listing_id,
        "title": title,
        "year": parsed['year'],
        "make": parsed['make'],
        "model": parsed['model'],
        "trim": trim,
        "price": parse_price(text(first(card, '[data-cmp="firstPrice"]'))),
        "mileage": mileage,
        "link": attr(first(card, 'a[data-cmp="link"]'), 'href'),
        "imageUrl": attr(first(card, 'img[data-cmp="inventoryImage"]'), 'src'),
        "condition": text(first(card, '[data-cmp="listingCondition"]')),
        "fuelType": text(first(card, '.fuel-type')),
        "dealerName": text(first(footer, '.ellipsis-truncated')) if footer else None,
        "dealerDistance": text(first(card, '[data-cmp="ownerDistance"]')),
        "isPriceDrop": first(card, '[data-cmp="reducedPrice"]') is not None,
        "isNewlyListed": first(card, '[data-cmp="newlyListed"]') is not None,
        "vhrBadge": text(first(card, '[data-cmp="VHRBadge"]')),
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
                result.errors.append(ExtractionError(index, CARD_SELECTOR, 'Missing listing ID or title'))
        except Exception as exc:
            result.errors.append(ExtractionError(index, CARD_SELECTOR, str(exc)))
    return result


def matches(url: str) -> bool:
    return bool(re.search(r'autotrader\.com\/cars-for-sale\/(?!vehicle\/)', url))


def parse_vehicle_inventory(vehicle: dict[str, Any]) -> dict[str, Any]:
    specs: list[dict[str, str]] = []
    for spec in (vehicle.get('specifications') or {}).values():
        if spec.get('label') and spec.get('value'):
            specs.append({"label": spec['label'], "value": spec['value']})
    existing = {item['label'] for item in specs}
    for label, value in [
        ('Body Style', ((vehicle.get('bodyStyles') or [{}])[0]).get('name')),
        ('Exterior Color', (vehicle.get('color') or {}).get('exteriorColor')),
        ('Interior Color', (vehicle.get('color') or {}).get('interiorColor')),
        ('Drive Type', (vehicle.get('driveType') or {}).get('description')),
        ('Engine', (vehicle.get('engine') or {}).get('name')),
        ('Fuel Type', (vehicle.get('fuelType') or {}).get('name')),
        ('Transmission', (vehicle.get('transmission') or {}).get('description')),
        ('Doors', vehicle.get('doors')),
        ('Seating', str(vehicle['seatCount']) if vehicle.get('seatCount') is not None else None),
    ]:
        if value and label not in existing:
            specs.append({"label": label, "value": value})
    eci = vehicle.get('electricComponentInfo')
    electric_info = {
        "batteryRange": eci.get('batteryRange'),
        "batteryType": eci.get('batteryType'),
        "batteryCapacity": eci.get('batteryCapacity'),
        "batteryEnergyCapacity": eci.get('batteryEnergyCapacity'),
        "batteryEfficiencyCity": eci.get('batteryEfficiencyCity'),
        "batteryEfficiencyHighway": eci.get('batteryEfficiencyHighway'),
        "batteryEfficiencyCombined": eci.get('batteryEfficiencyCombined'),
        "batteryMaximumChargeRate": eci.get('batteryMaximumChargeRate'),
        "chargingLevelMax": eci.get('chargingLevelMax'),
        "chargingPortSide": eci.get('chargingPortSide'),
        "connectorTypes": eci.get('connectorTypes'),
        "electricMotorCount": eci.get('electricMotorCount'),
        "epaChargeTimeAt240V": eci.get('epaChargeTimeAt240V'),
    } if isinstance(eci, dict) else None
    image_manifest = [
        {"name": item.get('alt') or f'image-{idx}', "src": item.get('src'), "width": item.get('width'), "height": item.get('height')}
        for idx, item in enumerate((vehicle.get('images') or {}).get('sources', []) or [])
        if item.get('src')
    ]
    pricing_history = [
        {"dateUpdated": entry['dateUpdated'], "price": entry['price']}
        for entry in vehicle.get('pricingHistory', []) or []
        if entry.get('dateUpdated') and entry.get('price')
    ]
    make = vehicle.get('make')
    model = vehicle.get('model')
    return {
        "listingId": vehicle.get('id'),
        "vin": vehicle.get('vin'),
        "stockId": vehicle.get('stockId'),
        "year": vehicle.get('year'),
        "make": make.get('name') if isinstance(make, dict) else (make or ''),
        "model": model.get('name') if isinstance(model, dict) else (model or ''),
        "trim": ((vehicle.get('trim') or {}).get('name') if isinstance(vehicle.get('trim'), dict) else None) or vehicle.get('atTrim'),
        "title": vehicle.get('title', ''),
        "listingType": vehicle.get('listingType'),
        "price": ((vehicle.get('pricingDetail') or {}).get('salePrice')),
        "mileage": ((vehicle.get('mileage') or {}).get('value')),
        "bodyStyle": ((vehicle.get('bodyStyles') or [{}])[0]).get('name'),
        "exteriorColor": (vehicle.get('color') or {}).get('exteriorColor'),
        "exteriorColorSimple": (vehicle.get('color') or {}).get('exteriorColorSimple'),
        "interiorColor": (vehicle.get('color') or {}).get('interiorColor'),
        "driveType": (vehicle.get('driveType') or {}).get('description'),
        "engine": (vehicle.get('engine') or {}).get('name'),
        "fuelType": (vehicle.get('fuelType') or {}).get('name'),
        "transmission": (vehicle.get('transmission') or {}).get('description'),
        "doors": vehicle.get('doors'),
        "electricVehicleRange": vehicle.get('electricVehicleRange'),
        "electricInfo": electric_info,
        "isReducedPrice": bool(vehicle.get('isReducedPrice', False)),
        "isNewlyListed": bool(vehicle.get('isNewlyListed', False)),
        "isHot": bool(vehicle.get('isHot', False)),
        "daysOnSite": vehicle.get('daysOnSite'),
        "ownerName": vehicle.get('ownerName'),
        "vhrPreview": vehicle.get('vhrPreview') if isinstance(vehicle.get('vhrPreview'), list) else [],
        "pricingHistory": pricing_history,
        "specs": specs,
        "imageManifest": image_manifest,
    }


def parse_detail_page_html(html: str) -> dict[str, Any] | None:
    match = re.search(r'<script\s+id="__NEXT_DATA__"\s+type="application/json">([\s\S]*?)</script>', html)
    if not match:
        return None
    try:
        data = json.loads(match.group(1))
    except Exception:
        return None
    inventory = (((data.get('props') or {}).get('pageProps') or {}).get('__eggsState') or {}).get('inventory')
    if not isinstance(inventory, dict) or not inventory:
        return None
    vehicles = list(inventory.values())
    vehicle = next((item for item in vehicles if item.get('vin')), vehicles[0])
    return parse_vehicle_inventory(vehicle)


def extract_vin_from_html(html: str) -> str | None:
    details = parse_detail_page_html(html)
    if details and details.get('vin'):
        return details['vin']
    match = re.search(r'"vin"\s*:\s*"([A-HJ-NPR-Z0-9]{17})"', html, re.I)
    return match.group(1) if match else None
