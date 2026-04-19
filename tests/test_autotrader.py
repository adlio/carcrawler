from carcrawler.sites import autotrader
from .conftest import read_fixture


def test_autotrader_fixture_extraction():
    result = autotrader.extract_all_listings(read_fixture('autotrader', 'autotrader-results.html'))
    assert len(result.errors) == 0
    assert [item['listingId'] for item in result.items] == ['776711560', '773906951', '772846828', '775024029', '768977930']
    assert result.items[0]['isNewlyListed'] is True
    assert result.items[1]['isPriceDrop'] is True
    assert result.items[3]['make'] == 'Mercedes-Benz'
    assert result.items[4]['dealerName'] == 'CarMax'


def test_autotrader_detail_parsing():
    vehicle = {
        'id': 773906951,
        'vin': '7PDSGGBA5TN078065',
        'stockId': 'TR078065',
        'year': 2026,
        'make': {'name': 'Rivian'},
        'model': {'name': 'R1S'},
        'trim': {'name': 'Adventure'},
        'title': 'Used 2026 Rivian R1S Adventure',
        'listingType': 'USED',
        'mileage': {'value': '1,200'},
        'pricingDetail': {'salePrice': 77990},
        'bodyStyles': [{'name': 'Sport Utility'}],
        'color': {'exteriorColor': 'La Silver', 'exteriorColorSimple': 'SILVER', 'interiorColor': 'Black'},
        'driveType': {'description': 'All wheel drive'},
        'engine': {'name': 'Electric'},
        'fuelType': {'name': 'Electric'},
        'transmission': {'description': 'Single-Speed'},
        'doors': '4',
        'electricVehicleRange': 258,
        'electricComponentInfo': {'batteryRange': 258, 'batteryType': 'Lithium-Ion', 'batteryEnergyCapacity': 235},
        'isReducedPrice': True,
        'daysOnSite': 34,
        'ownerName': 'D&C Motor Company',
        'vhrPreview': ['NO_ACCIDENTS_REPORTED'],
        'pricingHistory': [{'dateUpdated': '03.04.2026', 'price': '$84,990'}],
        'specifications': {'driveType': {'label': 'Drive Type', 'value': 'All Wheel Drive'}},
        'images': {'sources': [{'alt': 'Used 2026 Rivian R1S Adventure', 'src': 'https://images.example.com/1.jpg', 'width': 4032, 'height': 3024}]},
    }
    details = autotrader.parse_vehicle_inventory(vehicle)
    assert details['vin'] == '7PDSGGBA5TN078065'
    assert details['electricInfo']['batteryEnergyCapacity'] == 235
    assert {'label': 'Drive Type', 'value': 'All Wheel Drive'} in details['specs']
    assert details['imageManifest'][0]['src'] == 'https://images.example.com/1.jpg'

    html = '<script id="__NEXT_DATA__" type="application/json">{"props":{"pageProps":{"__eggsState":{"inventory":{"773906951":' + __import__('json').dumps(vehicle) + '}}}}}</script>'
    parsed = autotrader.parse_detail_page_html(html)
    assert parsed['listingId'] == 773906951
    assert autotrader.extract_vin_from_html(html) == '7PDSGGBA5TN078065'
    assert autotrader.parse_price('$52,345') == 52345
    assert autotrader.matches('https://www.autotrader.com/cars-for-sale/all-cars/rivian/r1s') is True
    assert autotrader.matches('https://www.autotrader.com/cars-for-sale/vehicle/1') is False
