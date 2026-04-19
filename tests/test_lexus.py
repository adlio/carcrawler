from carcrawler.sites import lexus
from .conftest import read_fixture


def test_lexus_fixture_extraction():
    result = lexus.extract_all_listings(read_fixture('lexus', 'lexus-results.html'))
    assert [item['vin'] for item in result.items] == ['2T2BAMCA4TC137546', '2T2HBMCA0TC200001', 'JTJDWRCA5TA050099']
    assert len(result.errors) == 1
    assert result.items[1]['isMonogram'] is True
    assert lexus.matches('https://www.lexus.com/search-inventory') is True
    assert lexus.matches('https://www.lexus.com/models/rx') is False


def test_lexus_parse_vehicle_data_and_cpo_fixture():
    vehicle = lexus.parse_vehicle_data({
        'vin': '2T2BAMCA4TC137546',
        'name': '2026 RX 350',
        'marketingSeries': 'RX',
        'year': '2026',
        'model': 'RX',
        'trim': {'value': 'RX 350', 'code': '9410-2026'},
        'stockNum': 'TC137546',
        'mileage': 0,
        'engine': {'value': 'Turbo in-line 4', 'code': 'TIL4'},
        'fuelType': {'code': 'G', 'value': 'Gas'},
        'drivetrain': {'value': 'AWD', 'code': 'awd'},
        'baseMsrp': 51325,
        'msrp': 53759,
        'price': 53759,
        'priceData': {'totalMsrp': 53759},
        'dealer': {'name': 'Lexus of Portland'},
        'extColor': {'value': 'Nightfall Mica', 'label': 'Nightfall Mica', 'code': '08X5', 'colorFamilies': ['red', 'blue']},
        'intColor': {'value': 'Black NuLuxe', 'label': 'Black NuLuxe', 'code': 'EA23'},
        'jelly': {'image': {'desktop': {'src': 'https://media.example.com/rx.png'}}},
        'category': ['SUV'],
        'href': False,
        'options': [{'optionCd': 'CK', 'marketingName': 'Cold Area Package'}],
    })
    assert vehicle['trim'] == {'value': 'RX 350', 'code': '9410-2026'}
    assert vehicle['href'] is False
    assert vehicle['options'][0]['optionCd'] == 'CK'

    cpo = lexus.extract_all_cpo_listings(read_fixture('lexus', 'lexus-cpo-results.html'))
    assert len(cpo.items) > 0
    first = cpo.items[0]
    assert first['vin']
    assert first['detailUrl']
    assert first['imageUrl']
