from carcrawler.sites import carmax
from .conftest import read_fixture


def test_parse_click_props_and_title():
    props = carmax.parse_click_props('StockNumber: 28099103,YMM: 2025 Rivian R1S,Price: 66998,Coming Soon: false')
    assert props['StockNumber'] == '28099103'
    parsed = carmax.parse_title('2025 Rivian R1S Adventure Dual-Motor Standard')
    assert parsed == {
        'year': 2025,
        'make': 'Rivian',
        'model': 'R1S',
        'trim': 'Adventure Dual-Motor Standard',
    }


def test_extract_all_listings_from_fixture():
    result = carmax.extract_all_listings(read_fixture('carmax', 'carmax-results.html'))
    assert len(result.errors) == 0
    assert [item['stockNumber'] for item in result.items] == ['27666208', '28164786', '28510169', '28480350', '28555001']
    bmw = result.items[0]
    assert bmw['trim'] == 'M50i'
    assert bmw['priceNumeric'] == 48998
    assert bmw['shippingCost'] == '$549 Shipping'
    assert bmw['monthlyEstimate'] == 'Est. $758 mo'
    assert result.items[1]['isReserved'] is True
    assert result.items[2]['isComingSoon'] is True
    assert result.items[3]['isMarkedDown'] is True


def test_carmax_detail_payload_helpers():
    assert carmax.extract_vin_from_html('<span aria-label="VIN: 7PDSGBBAXSN046004"></span>') == '7PDSGBBAXSN046004'
    specs = carmax.parse_specs_api([
        {'displayName': 'Battery', 'specifications': [{'displayName': 'Range', 'displayValue': '270 miles'}]},
        {'displayName': 'Overview', 'specifications': [{'displayName': 'Motor', 'displayValue': 'Electric'}]},
    ])
    assert {'label': 'Range', 'value': '270 miles'} in specs
    images = carmax.parse_image_manifest({'items': [
        {'type': 'image', 'name': 'hero.jpg', 'thumbnailUrl': '/thumb', 'fullSizeUrl': '/full', 'metadata': {}},
        {'type': '360', 'name': 'spin', 'thumbnailUrl': '/thumb2', 'fullSizeUrl': '/full2', 'metadata': {}},
    ]})
    assert images == [{'name': 'hero.jpg', 'type': 'image', 'category': None, 'thumbnailUrl': '/thumb', 'fullSizeUrl': '/full'}]
    assert carmax.parse_features([
        {'title': 'Power Seat(s)', 'hotspotType': 'Feature'},
        {'title': 'Reconditioning', 'hotspotType': 'Repair'},
    ]) == ['Power Seat(s)']
    assert carmax.matches('https://www.carmax.com/cars/rivian/r1s') is True
    assert carmax.matches('https://www.carmax.com/car/123') is False
