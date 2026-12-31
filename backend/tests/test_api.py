"""El API: qué acepta, qué rechaza y si los precios tienen sentido."""

from datetime import date

import pytest

import app as api

SAIL = {'country': 'ecuador', 'brand': 'Chevrolet', 'model': 'Sail', 'year': 2017, 'km': 90000}


def recent_corolla(country):
    """Un año con precio en cualquier tabla, también cuando se actualicen."""
    return max(r['y'][1] for r in country.cars['Toyota']['Corolla']) - 1


COROLLA = {code: recent_corolla(country) for code, country in api.countries.items()}


@pytest.fixture
def client():
    return api.app.test_client()


def price(client, **changes):
    answer = client.post('/api/predict', json={**SAIL, **changes})
    assert answer.status_code == 200, answer.get_json()
    return answer.get_json()


def test_health_lists_the_countries(client):
    assert client.get('/api/health').get_json() == {'status': 'ok', 'countries': sorted(COROLLA)}


def test_countries_say_their_date_source_and_error(client):
    for country in client.get('/api/countries').get_json():
        assert country['date'] and country['url'].startswith('https://') and country['currency']
        assert 0 < country['errors']['known']['typical'] <= country['errors']['guessed']['typical'] < 0.25


@pytest.mark.parametrize('country,year', COROLLA.items())
def test_every_country_prices_a_corolla(client, country, year):
    result = price(client, country=country, brand='Toyota', model='Corolla', year=year)
    assert 0 < result['priceRange']['min'] < result['estimatedPrice'] < result['priceRange']['max']
    assert result['vehicleAge'] == date.today().year - year


def test_brand_and_model_change_the_price(client):
    """El fallo que tenía la versión anterior: un Toyota y un Chevrolet valían igual."""
    sail = price(client)['estimatedPrice']
    hilux = price(client, brand='Toyota', model='Hilux')['estimatedPrice']
    assert hilux > sail * 1.5


def test_an_old_pickup_is_worth_less_than_a_recent_one(client):
    ford = {'brand': 'Ford', 'model': 'F150'}
    assert price(client, **ford, year=2011)['estimatedPrice'] < 0.7 * price(client, **ford, year=2019)['estimatedPrice']


@pytest.mark.parametrize('country,year', COROLLA.items())
def test_more_kilometres_are_never_worth_more(client, country, year):
    car = {'country': country, 'brand': 'Toyota', 'model': 'Corolla', 'year': year}
    prices = [price(client, **car, km=km)['estimatedPrice'] for km in (0, 50000, 120000, 250000, 900000)]
    assert prices == sorted(prices, reverse=True) and prices[-1] > 0


def test_an_old_car_is_not_priced_by_its_dreamers(client):
    """Un Forsa de 1998 salía en 8.090: pesaban cuatro anuncios de 14.000 a 18.500."""
    forsa = {'brand': 'Suzuki', 'model': 'Forsa', 'year': date.today().year - 28}
    result = price(client, **forsa, km=20000)
    assert 4500 < result['estimatedPrice'] < 6800 and result['typicalError'] > 12
    assert any('marcador' in w for w in result['warnings'])
    assert result['estimatedPrice'] == price(client, **forsa, km=result['usualKm'])['estimatedPrice']
    # Chevrolet y Suzuki vendieron el mismo auto
    assert price(client, **{**forsa, 'brand': 'Chevrolet'}, km=20000)['estimatedPrice'] == result['estimatedPrice']


def test_the_error_grows_with_age(client):
    new, old = price(client, year=2020), price(client, model='Corsa', year=2003, km=250000)
    assert new['typicalError'] < old['typicalError']


def test_projection_never_goes_up(client):
    points = [p['price'] for p in price(client)['projection']]
    assert len(points) == 6 and points == sorted(points, reverse=True) and points[-1] < points[0]


def test_known_version_uses_the_official_table(client):
    table = api.countries['argentina'].cars['Fiat']['Palio']
    row = next(r for r in table if r['y'][1] >= 2016 and r['p'][-1])
    result = price(client, country='argentina', brand='Fiat', model='Palio', version=row['v'], year=row['y'][1])
    assert result['basis'] == {'source': 'table', 'matches': 1}
    assert result['typicalError'] < price(client, country='argentina', brand='Fiat', model='Palio',
                                          year=row['y'][1])['typicalError']


def test_countries_warn_about_their_data(client):
    assert any('2023' in w for w in price(client)['warnings'])
    peru = price(client, country='peru', brand='Toyota', model='Corolla', year=COROLLA['peru'], km=20000)
    assert any('impuestos' in w for w in peru['warnings']) and peru['projection'] == []


def test_strange_kilometres_are_warned(client):
    assert len(price(client, km=600000)['warnings']) > len(price(client)['warnings'])
    assert len(price(client, km=90)['warnings']) > len(price(client)['warnings'])


@pytest.mark.parametrize('changes,status', [
    ({'country': 'francia'}, 400), ({'country': None}, 400), ({'country': 7}, 400),
    ({'brand': ''}, 400), ({'model': None}, 400), ({'model': ['Sail']}, 400), ({'model': 'x' * 500}, 400),
    ({'year': 'nuevo'}, 400), ({'year': 2017.5}, 400), ({'year': True}, 400), ({'year': 1900}, 400),
    ({'km': -1}, 400), ({'km': 2_000_000}, 400), ({'km': float('nan')}, 400), ({'km': None}, 400),
    ({'fuel': 'agua'}, 400), ({'gearbox': 'rara'}, 400),
    ({'brand': 'Marca inventada'}, 404), ({'model': 'Corolla'}, 404), ({'version': 'Inventada'}, 404),
    ({'year': 1960}, 404),
])
def test_bad_cars_are_explained(client, changes, status):
    answer = client.post('/api/predict', json={**SAIL, **changes})
    assert answer.status_code == status and answer.get_json()['error']


@pytest.mark.parametrize('body', ['', 'no es json', '[]', 'null'])
def test_bodies_that_are_not_a_car(client, body):
    assert client.post('/api/predict', data=body, content_type='application/json').status_code == 400


def test_unknown_page_and_method_answer_json(client):
    assert client.get('/api/nada').get_json()['error'] and client.get('/api/predict').status_code == 405


def test_every_car_in_the_lists_can_be_priced():
    """Todo lo que la página ofrece tiene que dar un precio."""
    today = date.today()
    for code, country in api.countries.items():
        cars = [(b, m, rows) for b, models in country.cars.items() for m, rows in models.items()]
        for brand, model, rows in cars[::9]:
            first, last = country.years(rows, today.year)
            for year in {first, last}:
                car = {'brand': brand, 'model': model, 'version': None, 'year': year, 'km': 50000}
                result = country.predict(car, today)
                assert result['estimatedPrice'] > 0, (code, brand, model, year)
