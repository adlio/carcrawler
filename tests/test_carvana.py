from carcrawler.sites import carvana
from .conftest import read_fixture


def test_carvana_fixture_extraction():
    result = carvana.extract_all_listings(read_fixture('carvana', 'carvana-results.html'))
    assert len(result.errors) == 0
    assert [item['vehicleId'] for item in result.items] == ['4298333', '4256060', '4039760', '3844009', '4213039']
    first = result.items[0]
    assert first['title'] == '2026 Rivian R1S'
    assert first['batteryPack'] == 'Standard'
    assert first['isFreeShipping'] is True
    assert result.items[1]['isPriceDrop'] is True
    assert result.items[2]['isGreatDeal'] is True
    assert result.items[3]['statusTag'] == 'Purchase in progress'
    assert result.items[4]['make'] == 'Mercedes-Benz'


def test_carvana_parsing_helpers_and_detail_page():
    assert carvana.parse_native_payload('{"vehicleId":4298333}') == {'vehicleId': '4298333'}
    assert carvana.parse_title('2026 Hyundai Santa Fe') == {'year': 2026, 'make': 'Hyundai', 'model': 'Santa Fe'}
    assert carvana.parse_price('$73,590') == 73590
    assert carvana.parse_battery_pack('Dual Large Dual-Motor') == 'Large'
    html = '<script id="__NEXT_DATA__" type="application/json">{"props":{"pageProps":{"forProviders":{"forVehicleContext":{"vehicleDetails":{"vehicleId":3844009,"vin":"7PDSGABA0RN043651","year":2024,"make":"Rivian","model":"R1S","horsePower":835,"evRange":274,"fuelDescription":"Electric","vexVdpImageData":{"heroes":{"hero":"https://example.com/hero.jpg"},"features":[{"title":"Seats","location":"interior","imageUrl":"https://example.com/seat.jpg"}]},"highlights":[{"tagName":"No Reported Accidents"}]}}}}}}</script>'
    details = carvana.parse_detail_page_html(html)
    assert details['vin'] == '7PDSGABA0RN043651'
    assert {'label': 'Horsepower', 'value': '835'} in details['specs']
    assert details['imageManifest'][0]['category'] == 'hero'
    assert details['highlights'] == ['No Reported Accidents']
    assert carvana.extract_vin_from_html(html) == '7PDSGABA0RN043651'
    assert carvana.matches('https://www.carvana.com/cars/rivian-r1s') is True
    assert carvana.matches('https://www.carvana.com/vehicle/123') is False
