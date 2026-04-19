from carcrawler.sites import dealer
from .conftest import read_fixture


def test_detect_platform_priority_and_unknown():
    assert dealer.detect_platform('<head><script src="/dealeron.js"></script><link href="https://cdn-ds.com/style.css"></head>') == 'dealeron'
    assert dealer.detect_platform('<head><script src="https://websites.api.teamvelocityportal.com/widget.js"></script></head>') == 'team-velocity'
    assert dealer.detect_platform('<html><body><p>Hello</p></body></html>') is None


def test_dealerfire_extraction():
    html = read_fixture('dealer', 'dealerfire-card.html')
    result = dealer.dealerfire_extract_all(html)
    assert len(result.errors) == 0
    assert result.items[0]['vin'] == 'WP0AB2A94LS229362'
    assert result.items[0]['price'] == 157977
    assert result.items[0]['exteriorColor'] == 'Black'


def test_dealerinspire_extraction():
    html = '''
    <html><head><script src="https://di-shared-assets.dealerinspire.com/tracker.js"></script></head><body>
      <div id="hits">
        <div class="result-wrap" data-vehicle='{"vin":"JTDB4MEE0T3044365","stock":"26781","type":"New","year":"2026","make":"Toyota","model":"Corolla","trim":"LE","exterior_color":"Classic Silver Metallic","price":24594,"msrp":24594}'>
          <a class="hit-link" href="https://dealer.com/inventory/new-2026-toyota-corolla-le/">Detail</a>
          <div class="hit-image"><img src="https://images.example.com/corolla.jpg"></div>
          <li data-testid="interior-color">Interior: Black Fabric</li>
        </div>
      </div>
    </body></html>
    '''
    result = dealer.extract_all_listings(html)
    assert result.items[0]['vin'] == 'JTDB4MEE0T3044365'
    assert result.items[0]['condition'] == 'new'


def test_dealeron_jsonld_and_card_enrichment():
    jsonld_html = '<html><head>' + read_fixture('dealer', 'dealeron-jsonld.html') + '</head><body></body></html>'
    result = dealer.dealeron_extract_all(jsonld_html)
    assert len(result.items) == 2
    assert result.items[0]['vin'] == 'WBA63DA0XSCU55184'

    card_html = '<html><head><script src="/dealeron.js"></script></head><body>' + read_fixture('dealer', 'dealeron-card.html') + '</body></html>'
    card_result = dealer.extract_all_listings(card_html)
    assert card_result.items[0]['vin'] == 'WBA63DA0XSCU55184'
    assert card_result.items[0]['price'] == 61480
    assert card_result.items[0]['model'] == '4 Series'


def test_team_velocity_extraction_and_jsonld_fallback():
    html = '''
    <html><head>
      <script src="https://websites.api.teamvelocityportal.com/widget.js"></script>
      <script type="application/ld+json">{"@type":"Car","vehicleIdentificationNumber":"5XXG34J29NG158565","model":"K5","sku":"KD0477A","brand":"Kia","vehicleModelDate":"2022","color":"Passion Red","vehicleInteriorColor":"Black","itemCondition":"https://schema.org/UsedCondition","mileageFromOdometer":{"value":"51005"},"offers":{"price":"21965","url":"https://dealer.com/viewdetails/used/5xxg34j29ng158565/2022-kia-k5"},"name":"Used 2022 Kia K5 EX"}</script>
    </head><body>
      <div class="clean-design-srp-card" data-itemid="Kia-K5-EX-5XXG34J29NG158565">
        <em data-vin="5XXG34J29NG158565"></em>
        <h1 class="vehiclebox-title-main">2022 Kia K5 EX FWD</h1>
        <div class="vehiclebox-msrp">$24,965</div>
        <div id="5xxg34j29ng158565-your-price">$21,965</div>
        <div id="copy_stock">KD0477A</div>
        <a href="https://dealer.com/viewdetails/used/5xxg34j29ng158565/2022-kia-k5">View</a>
        <span class="details-item-label">Mileage</span><span class="details-item-value">51,005 Miles</span>
        <span class="details-item-label">Exterior</span><span class="details-item-value">Passion Red</span>
        <span class="details-item-label">Interior</span><span class="details-item-value">Black</span>
      </div>
    </body></html>
    '''
    result = dealer.extract_all_listings(html)
    assert result.items[0]['vin'] == '5XXG34J29NG158565'
    assert result.items[0]['price'] == 21965
    assert result.items[0]['mileage'] == 51005
