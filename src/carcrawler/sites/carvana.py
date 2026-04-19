from __future__ import annotations

import json
import re
from typing import Any

from bs4 import Tag

from ..html import all_, attr, first, parse_html, text
from ..models import ExtractionError, ExtractionResult

CARD_SELECTOR = '[data-testid="result-tile"]'
RESULTS_CONTAINER_SELECTOR = '#results-section'


def parse_native_payload(raw: str) -> dict[str, str] | None:
    try:
        data = json.loads(raw)
    except Exception:
        return None
    vehicle_id = data.get('vehicleId')
    if vehicle_id is None:
        return None
    return {"vehicleId": str(vehicle_id)}


def parse_title(title: str) -> dict[str, Any]:
    match = re.match(r'^(\d{4})\s+(\S+)\s+(.+)$', title)
    if not match:
        return {"year": None, "make": None, "model": None}
    return {"year": int(match.group(1)), "make": match.group(2), "model": match.group(3).strip()}


def parse_price(value: str | None) -> int | None:
    if not value:
        return None
    match = re.search(r'\$(\d+)', value.replace(',', ''))
    return int(match.group(1)) if match else None


def parse_battery_pack(trim: str | None) -> str | None:
    if not trim:
        return None
    match = re.search(r'\b(Standard|Large|Max)\b', trim)
    return match.group(1) if match else None


def extract_listing(card: Tag) -> dict[str, Any] | None:
    link = first(card, 'a[href*="/vehicle/"]')
    if not link:
        return None
    payload = parse_native_payload(attr(link, 'data-native-payload') or '')
    if not payload:
        return None
    title = text(first(card, '[data-testid="make-model"]')) or ''
    if not title:
        return None
    parsed = parse_title(title)
    trim_mileage = first(card, '[data-testid="trim-mileage"]')
    trim = text(first(trim_mileage, 'p')) if trim_mileage else None
    tag_texts = text(first(card, '[data-testid="deal-tags-wrapper"]')) or ''
    return {
        "vehicleId": payload['vehicleId'],
        "title": title,
        "year": parsed['year'],
        "make": parsed['make'],
        "model": parsed['model'],
        "trim": trim,
        "price": text(first(card, '[data-testid="price"]')),
        "priceNumeric": parse_price(text(first(card, '[data-testid="price"]'))),
        "originalPrice": re.sub(r' - Original Price\s*$', '', text(first(card, '[data-testid="original-price"]')) or '') or None,
        "mileage": text(first(trim_mileage, 'span')) if trim_mileage else None,
        "link": attr(link, 'href'),
        "imageUrl": attr(first(card, 'img[data-testid="vehicle-image"]'), 'src'),
        "monthlyPayment": text(first(card, '[data-testid="monthly-payment"]')),
        "downPayment": attr(first(card, '[data-testid="down-payment"]'), 'data-down-payment'),
        "shippingCost": text(first(card, '[data-testid="shipping-cost"]')),
        "isFreeShipping": first(card, '[data-testid="free-shipping"]') is not None,
        "deliveryEstimate": text(first(card, '[data-testid="get-it-by"]')),
        "isPriceDrop": 'Price Drop' in tag_texts,
        "isGreatDeal": 'Great Deal' in tag_texts,
        "statusTag": text(first(card, '[data-testid="status-tag-wrapper"]')),
        "batteryPack": parse_battery_pack(trim),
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
                result.errors.append(ExtractionError(index, CARD_SELECTOR, 'Missing vehicle ID or title'))
        except Exception as exc:
            result.errors.append(ExtractionError(index, CARD_SELECTOR, str(exc)))
    return result


def matches(url: str) -> bool:
    return bool(re.search(r'carvana\.com\/cars(\/|$|\?)', url))


def parse_vehicle_details(vd: dict[str, Any]) -> dict[str, Any]:
    specs: list[dict[str, str]] = []
    for label, value in [
        ('Body Type', vd.get('bodyType')),
        ('Exterior Color', vd.get('exteriorColor')),
        ('Interior Color', vd.get('interiorColor')),
        ('Drivetrain', vd.get('drivetrainDescription')),
        ('Engine', vd.get('engineDescription')),
        ('Transmission', vd.get('transmission')),
        ('Fuel Type', vd.get('fuelDescription')),
        ('Horsepower', str(vd['horsePower']) if vd.get('horsePower') is not None else None),
        ('EV Range', f"{vd['evRange']} miles" if vd.get('evRange') is not None else None),
        ('Seating', str(vd['seating']) if vd.get('seating') is not None else None),
        ('Doors', str(vd['doors']) if vd.get('doors') is not None else None),
        ('Curb Weight', f"{vd['curbWeight']} lbs" if vd.get('curbWeight') is not None else None),
        ('Wheelbase', f"{vd['wheelbase']} in" if vd.get('wheelbase') is not None else None),
        ('Tow Capacity', f"{vd['towCapacity']} lbs" if vd.get('towCapacity') is not None else None),
        ('Ground Clearance', f"{vd['groundClearance']} in" if vd.get('groundClearance') is not None else None),
        ('MPGe City', str(vd['evMpgeCity']) if vd.get('evMpgeCity') is not None else None),
        ('MPGe Highway', str(vd['evMpgeHighway']) if vd.get('evMpgeHighway') is not None else None),
    ]:
        if value:
            specs.append({"label": label, "value": value})

    vex = vd.get('vexVdpImageData') or {}
    features = [
        {"title": item.get('title'), "location": item.get('location') or 'unknown', "imageUrl": item.get('imageUrl')}
        for item in vex.get('features', []) or []
    ]

    image_manifest: list[dict[str, Any]] = []
    hero = ((vex.get('heroes') or {}).get('hero')) if isinstance(vex, dict) else None
    if hero:
        image_manifest.append({"name": 'hero', "category": 'hero', "imageUrl": hero})
    for item in vex.get('features', []) or []:
        if item.get('imageUrl'):
            slug = re.sub(r'\s+', '-', item.get('title', 'unknown')).lower()
            image_manifest.append({"name": f'feature-{slug}', "category": item.get('location') or 'feature', "imageUrl": item['imageUrl']})
    for idx, item in enumerate(vex.get('cutouts', []) or []):
        if item.get('desktopURL'):
            image_manifest.append({"name": f'cutout-{idx}', "category": 'cutout', "imageUrl": item['desktopURL']})
    for idx, item in enumerate(vex.get('imperfections', []) or []):
        if item.get('imageUrl'):
            image_manifest.append({"name": f'imperfection-{idx}', "category": 'imperfection', "imageUrl": item['imageUrl']})

    highlights = [item['tagName'] for item in vd.get('highlights', []) or [] if item.get('tagName')]
    location = vd.get('location')

    return {
        "vehicleId": vd.get('vehicleId'),
        "stockNumber": vd.get('stockNumber'),
        "vin": vd.get('vin'),
        "year": vd.get('year'),
        "make": vd.get('make'),
        "model": vd.get('model'),
        "trim": vd.get('trim'),
        "price": vd.get('price'),
        "mileage": vd.get('mileage'),
        "bodyType": vd.get('bodyType'),
        "exteriorColor": vd.get('exteriorColor'),
        "interiorColor": vd.get('interiorColor'),
        "drivetrain": vd.get('drivetrainDescription'),
        "engine": vd.get('engineDescription'),
        "transmission": vd.get('transmission'),
        "fuelType": vd.get('fuelDescription'),
        "horsepower": vd.get('horsePower'),
        "evRange": vd.get('evRange'),
        "seating": vd.get('seating'),
        "doors": vd.get('doors'),
        "saleStatus": vd.get('saleStatus'),
        "location": {"city": location.get('city'), "state": location.get('stateAbbreviation')} if location else None,
        "specs": specs,
        "features": features,
        "imageManifest": image_manifest,
        "highlights": highlights,
    }


def parse_detail_page_html(html: str) -> dict[str, Any] | None:
    match = re.search(r'<script\s+id="__NEXT_DATA__"\s+type="application/json">([\s\S]*?)</script>', html)
    if not match:
        return None
    try:
        data = json.loads(match.group(1))
    except Exception:
        return None
    vd = (((data.get('props') or {}).get('pageProps') or {}).get('forProviders') or {}).get('forVehicleContext', {}).get('vehicleDetails')
    if not vd:
        return None
    return parse_vehicle_details(vd)


def extract_vin_from_html(html: str) -> str | None:
    details = parse_detail_page_html(html)
    if details and details.get('vin'):
        return details['vin']
    match = re.search(r'"vin"\s*:\s*"([A-HJ-NPR-Z0-9]{17})"', html, re.I)
    return match.group(1) if match else None
