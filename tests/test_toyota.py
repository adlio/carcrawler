from carcrawler.sites import toyota
from .conftest import read_fixture


def test_toyota_fixture_extraction():
    result = toyota.extract_all_listings(read_fixture('toyota', 'toyota-results.html'))
    assert len(result.errors) == 0
    assert [item['vin'] for item in result.items] == [
        '4T1DAACK5TU18C972',
        '4T1DAACK1TU22B456',
        'JTDBAMDE5TJ12A789',
        '2T3P1RFV8TW34D567',
    ]
    first = result.items[0]
    assert first['isSmartPath'] is True
    assert first['priceNumeric'] == 30814
    assert result.items[3]['buildPhase'] is not None
    assert toyota.matches('https://www.toyota.com/search-inventory/model/camry') is True
    assert toyota.matches('https://www.toyota.com/camry') is False


def test_toyota_parse_vehicle_data_and_cpo_vehicle():
    vehicle = toyota.parse_vehicle_data({
        'vin': '4T1DAACK5TU18C972',
        'name': '2026 Camry LE',
        'marketingSeries': 'Camry',
        'year': '2026',
        'model': 'Camry',
        'trim': {'value': 'Camry LE', 'code': '2559-2026'},
        'mileage': 0,
        'isSmartPath': True,
        'engine': {'value': '2.5L Hybrid', 'code': '24CGH'},
        'fuelType': {'value': 'Hybrid', 'code': 'B'},
        'drivetrain': {'value': 'Front-Wheel Drive', 'code': 'FWD'},
        'baseMsrp': 29300,
        'msrp': 30814,
        'price': 30814,
        'priceData': {'advertizedPrice': 30814, 'totalMsrp': 30814, 'baseMsrp': 29300},
        'dealer': {'code': '36097', 'name': 'Toyota of Portland', 'distance': 1, 'isSmartPath': True, 'dealerSiteURL': 'https://example.com'},
        'extColor': {'value': 'Reservoir Blue', 'label': 'Reservoir Blue', 'hex': '1A1C37', 'code': '08Q4', 'colorFamilies': ['Blue']},
        'intColor': {'value': 'Black Fabric', 'label': 'Black Fabric', 'code': 'FA20'},
        'jelly': {'image': {'desktop': {'src': 'https://media.example.com/camry.png'}}},
        'estMpg': '52/49 est. mpg',
        'modelData': {'marketingName': 'Camry LE'},
        'category': ['Electrified'],
        'inventoryStatus': 'Vehicle is in build phase',
        'href': 'https://smartpath.example.com',
        'vdpUrl': 'https://dealer.example.com',
        'options': [],
    })
    assert vehicle['trim'] == 'Camry LE'
    assert vehicle['dealer']['isSmartPath'] is True
    assert vehicle['imageUrl'] == 'https://media.example.com/camry.png'

    cpo = toyota.parse_cpo_vehicle({
        'vin': '2T3MWRFV2RW245706',
        'year': 2024,
        'stockNumber': 'T14200',
        'marketingSeries': 'RAV4 HYBRID',
        'mileage': '38742',
        'brand': 'TOYOTA',
        'owningDealerName': 'Toyota of Portland',
        'engine': {'name': '4 Cylinder Engine', 'horsePower': 219, 'marketingFuelType': 'Hybrid', 'noOfCylinders': '4'},
        'transmission': {'transmissionDescription': 'CVT'},
        'drivetrain': {'title': 'All-Wheel Drive', 'code': 'AWD'},
        'price': {'sellingPrice': 33994, 'baseMsrp': 31725, 'totalMsrp': 34109, 'advertizedPrice': 33994},
        'extColor': {'marketingName': 'ICE CAP', 'hexCode': '#FFFFFF'},
        'intColor': {'marketingName': 'BLACK'},
        'mpg': {'city': 41, 'combined': 39, 'highway': 38},
        'media': [{'href': 'https://cdn.example.com/img1.jpg', 'visible': True}, {'href': 'https://cdn.example.com/img2.jpg', 'visible': False}],
        'options': [{'marketingName': 'Premium Package'}],
        'carFaxReport': {'ownerHistory': {'oneOwner': True}, 'accident': {'hasAccidents': False}, 'useType': {'isPersonalUse': True}},
        'model': {'modelDescription': 'RAV4 Hybrid', 'modelName': 'RAV4 HYBRID', 'modelYear': '2024', 'marketingTitle': 'RAV4 Hybrid LE'},
    })
    assert cpo['imageUrls'] == ['https://cdn.example.com/img1.jpg']
    assert cpo['options'] == ['Premium Package']
    assert cpo['carfaxNoAccidents'] is True
