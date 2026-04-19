from __future__ import annotations

import re
from typing import Any

from bs4 import Tag

from ..html import attr, first, parse_html, text
from ..models import ExtractionError, ExtractionResult

RESULTS_CONTAINER_SELECTOR = '[data-testid="TileGrid"]'
VIN_FROM_ARIA = re.compile(r'^([A-HJ-NPR-Z0-9]{17})-compare')
VIN_FROM_HEART_ID = re.compile(r'inv-([A-HJ-NPR-Z0-9]{17})-')


def extract_vin(card: Tag) -> str | None:
    compare_input = first(card, 'input[aria-label$="-compare-vehicle-toggle"]')
    if compare_input:
        label = attr(compare_input, 'aria-label') or ''
        match = VIN_FROM_ARIA.search(label)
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
    year_match = re.match(r'^(\d{4})\s+', title)
    title_without_year = title[len(year_match.group(0)):] if year_match else title
    parts = title_without_year.split()
    model = parts[0] if parts else None
    trim = ' '.join(parts[1:]) or None if len(parts) > 1 else None
    price_text = text(first(card, '[data-testid="PriceBaseToyota"]'))
    price_numeric = None
    if price_text:
        match = re.search(r'\$(\d+)', price_text.replace(',', ''))
        price_numeric = int(match.group(1)) if match else None
    return {
        "vin": vin,
        "title": title,
        "year": year_match.group(1) if year_match else None,
        "make": 'Toyota',
        "model": model,
        "trim": trim,
        "price": price_text,
        "priceNumeric": price_numeric,
        "dealerText": text(first(card, '[data-testid="DealerBaseToyota"]')),
        "tags": text(first(card, '[data-testid="VehicleTagsBase"]')),
        "matchStatus": text(first(card, '[data-testid="StatusMatchToyotaBase"]')),
        "isSmartPath": first(card, 'img[alt="Toyota smart path"]') is not None,
        "buildPhase": text(first(card, '[data-testid="BuildPhaseBase"]')),
        "link": attr(first(card, '[data-testid="CTASBase"] a'), 'href'),
        "imageUrl": attr(first(card, '[data-testid="JellyCarouselBase"] img'), 'src'),
    }


def extract_all_listings(html: str) -> ExtractionResult[dict[str, Any]]:
    soup = parse_html(html)
    container = first(soup, RESULTS_CONTAINER_SELECTOR)
    result: ExtractionResult[dict[str, Any]] = ExtractionResult()
    if not container:
        return result
    cards = list(container.find_all('div', recursive=False))
    for index, card in enumerate(cards):
        try:
            item = extract_listing(card)
            if item:
                result.items.append(item)
            else:
                result.errors.append(ExtractionError(index, ':scope > div', 'Missing VIN or title'))
        except Exception as exc:
            result.errors.append(ExtractionError(index, ':scope > div', str(exc)))
    return result


def matches(url: str) -> bool:
    return bool(re.search(r'toyota\.com\/search-inventory', url) or re.search(r'toyotacertified\.com\/inventory', url))


def parse_vehicle_data(data: Any) -> dict[str, Any] | None:
    if not isinstance(data, dict):
        return None
    vin = data.get('vin')
    if not isinstance(vin, str) or not re.fullmatch(r'[A-HJ-NPR-Z0-9]{17}', vin):
        return None
    price_data = data.get('priceData')
    dealer = data.get('dealer')
    ext_color = data.get('extColor')
    int_color = data.get('intColor')
    trim_data = data.get('trim') or {}
    model_data = data.get('modelData') or {}
    image_url = (((data.get('jelly') or {}).get('image') or {}).get('desktop') or {}).get('src')
    return {
        "vin": vin,
        "name": data.get('name'),
        "marketingSeries": data.get('marketingSeries'),
        "year": data.get('year'),
        "model": data.get('model'),
        "trim": trim_data.get('value') if isinstance(trim_data, dict) else None or model_data.get('marketingName'),
        "trimCode": trim_data.get('code') if isinstance(trim_data, dict) else None,
        "stockNum": data.get('stockNum'),
        "mileage": data.get('mileage') if isinstance(data.get('mileage'), int) else None,
        "description": data.get('description'),
        "isElectric": bool(data.get('isElectric', False)),
        "isPreSold": bool(data.get('isPreSold', False)),
        "isSmartPath": bool(data.get('isSmartPath', False)),
        "engine": (data.get('engine') or {}).get('value'),
        "engineCode": (data.get('engine') or {}).get('code'),
        "fuelType": (data.get('fuelType') or {}).get('value'),
        "fuelTypeCode": (data.get('fuelType') or {}).get('code'),
        "drivetrain": (data.get('drivetrain') or {}).get('value'),
        "drivetrainCode": (data.get('drivetrain') or {}).get('code'),
        "baseMsrp": data.get('baseMsrp'),
        "msrp": data.get('msrp'),
        "price": data.get('price'),
        "priceData": {
            "advertizedPrice": price_data.get('advertizedPrice'),
            "nonSpAdvertizedPrice": price_data.get('nonSpAdvertizedPrice'),
            "totalMsrp": price_data.get('totalMsrp'),
            "sellingPrice": price_data.get('sellingPrice'),
            "dph": price_data.get('dph'),
            "dioTotalMsrp": price_data.get('dioTotalMsrp'),
            "dioTotalDealerSellingPrice": price_data.get('dioTotalDealerSellingPrice'),
            "dealerCashApplied": price_data.get('dealerCashApplied'),
            "baseMsrp": price_data.get('baseMsrp'),
        } if isinstance(price_data, dict) else None,
        "dealer": {
            "code": dealer.get('code'),
            "name": dealer.get('name'),
            "distance": dealer.get('distance'),
            "isPMA": bool(dealer.get('isPMA', False)),
            "isSmartPath": bool(dealer.get('isSmartPath', False)),
            "dealerSiteURL": dealer.get('dealerSiteURL'),
        } if isinstance(dealer, dict) else None,
        "extColor": {
            "value": ext_color.get('value'),
            "label": ext_color.get('label'),
            "hex": ext_color.get('hex'),
            "code": ext_color.get('code'),
            "colorFamilies": ext_color.get('colorFamilies') if isinstance(ext_color.get('colorFamilies'), list) else [],
        } if isinstance(ext_color, dict) else None,
        "intColor": {
            "value": int_color.get('value'),
            "label": int_color.get('label'),
            "code": int_color.get('code'),
        } if isinstance(int_color, dict) else None,
        "imageUrl": image_url,
        "estMpg": data.get('estMpg'),
        "category": data.get('category') if isinstance(data.get('category'), list) else [],
        "inventoryStatus": data.get('inventoryStatus'),
        "href": data.get('href') if isinstance(data.get('href'), str) else None,
        "vdpUrl": data.get('vdpUrl'),
        "options": data.get('options') if isinstance(data.get('options'), list) else [],
    }


def parse_cpo_vehicle(data: Any) -> dict[str, Any] | None:
    if not isinstance(data, dict):
        return None
    vin = data.get('vin')
    year = data.get('year')
    if not isinstance(vin, str) or not re.fullmatch(r'[A-HJ-NPR-Z0-9]{17}', vin):
        return None
    if not isinstance(year, int):
        return None
    media = data.get('media') if isinstance(data.get('media'), list) else []
    options = data.get('options') if isinstance(data.get('options'), list) else []
    image_urls = [item['href'] for item in media if isinstance(item, dict) and item.get('href') and item.get('visible') is not False]
    option_names = [item['marketingName'] for item in options if isinstance(item, dict) and isinstance(item.get('marketingName'), str)]
    return {
        "vin": vin,
        "stockNumber": data.get('stockNumber'),
        "year": year,
        "marketingSeries": data.get('marketingSeries'),
        "model": (data.get('model') or {}).get('modelDescription'),
        "modelName": (data.get('model') or {}).get('modelName'),
        "modelYear": (data.get('model') or {}).get('modelYear'),
        "marketingTitle": (data.get('model') or {}).get('marketingTitle'),
        "grade": data.get('grade'),
        "mileage": int(data['mileage']) if str(data.get('mileage', '')).isdigit() else None,
        "certificationType": data.get('certificationType'),
        "certificationStatus": data.get('certificationStatus'),
        "bodyStyle": data.get('bodyStyle'),
        "brand": data.get('brand') if isinstance(data.get('brand'), str) else 'TOYOTA',
        "isPreviousRental": bool(data.get('isPreviousRental', False)),
        "dealerCode": data.get('dealerCd'),
        "dealerName": data.get('owningDealerName'),
        "vehicleComments": data.get('vehicleComments'),
        "engineName": (data.get('engine') or {}).get('name'),
        "horsePower": (data.get('engine') or {}).get('horsePower'),
        "fuelType": (data.get('engine') or {}).get('marketingFuelType'),
        "cylinders": (data.get('engine') or {}).get('noOfCylinders'),
        "transmission": (data.get('transmission') or {}).get('transmissionDescription'),
        "drivetrain": (data.get('drivetrain') or {}).get('title'),
        "drivetrainCode": (data.get('drivetrain') or {}).get('code'),
        "sellingPrice": (data.get('price') or {}).get('sellingPrice'),
        "baseMsrp": (data.get('price') or {}).get('baseMsrp'),
        "totalMsrp": (data.get('price') or {}).get('totalMsrp'),
        "advertizedPrice": (data.get('price') or {}).get('advertizedPrice'),
        "extColorName": (data.get('extColor') or {}).get('marketingName'),
        "extColorHex": (data.get('extColor') or {}).get('hexCode'),
        "intColorName": (data.get('intColor') or {}).get('marketingName'),
        "mpgCity": (data.get('mpg') or {}).get('city'),
        "mpgHighway": (data.get('mpg') or {}).get('highway'),
        "mpgCombined": (data.get('mpg') or {}).get('combined'),
        "imageUrls": image_urls,
        "options": option_names,
        "carfaxOneOwner": bool(((data.get('carFaxReport') or {}).get('ownerHistory') or {}).get('oneOwner', False)),
        "carfaxNoAccidents": ((data.get('carFaxReport') or {}).get('accident') or {}).get('hasAccidents') is False,
        "carfaxPersonalUse": bool(((data.get('carFaxReport') or {}).get('useType') or {}).get('isPersonalUse', False)),
    }
