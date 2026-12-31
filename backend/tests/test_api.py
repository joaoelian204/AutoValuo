import io
from datetime import date

import pytest

import app as api
from model import BASE_DATA

CAR = {
    'Year': 2015, 'Present_Price': 9.85, 'Kms_Driven': 6900, 'Fuel_Type': 'Petrol',
    'Seller_Type': 'Dealer', 'Transmission': 'Manual', 'Owner': 0,
}


@pytest.fixture
def client():
    return api.app.test_client()


def estimate(client, **changes):
    response = client.post('/api/predict', json={**CAR, **changes})
    assert response.status_code == 200, response.json
    return response.json


def test_health(client):
    assert client.get('/api/health').json['model_trained'] is True


def test_model_quality(client):
    metrics = client.get('/api/model-info').json['info']['metrics']
    assert metrics['r2_score'] > 0.9
    assert metrics['typical_error'] < 0.15


def test_prediction_is_coherent(client):
    result = estimate(client)
    price = result['estimatedPrice']
    assert 0 < result['priceRange']['min'] < price < result['priceRange']['max'] <= 9.85
    assert result['projection'][0] == {'year': date.today().year, 'price': price}
    prices = [point['price'] for point in result['projection']]
    assert len(prices) == 6 and prices == sorted(prices, reverse=True)


def test_older_and_more_driven_cars_are_worth_less(client):
    year = date.today().year
    by_age = [estimate(client, Year=year - age)['estimatedPrice'] for age in range(0, 25, 3)]
    by_kms = [estimate(client, Kms_Driven=k)['estimatedPrice'] for k in (0, 30000, 90000, 400000)]
    assert all(a > b for a, b in zip(by_age, by_age[1:]))
    assert all(a > b for a, b in zip(by_kms, by_kms[1:]))


def test_expensive_cars_are_not_capped(client):
    """Antes, cualquier auto de más de 35 mil daba el mismo precio."""
    prices = [estimate(client, Present_Price=p)['estimatedPrice'] for p in (35, 90, 200, 500)]
    assert all(b > a * 1.5 for a, b in zip(prices, prices[1:]))


@pytest.mark.parametrize('changes', [{}, {'Owner': 2}, {'Year': date.today().year, 'Kms_Driven': 0}])
def test_factors_explain_the_whole_price(client, changes):
    result = estimate(client, **changes)
    total = sum(factor['amount'] for factor in result['factors'])
    assert total == pytest.approx(result['estimatedPrice'] - CAR['Present_Price'], abs=0.005)
    assert [factor['key'] for factor in result['factors']] == ['type', 'age', 'kms', 'owners']


def test_warns_outside_known_data(client):
    assert estimate(client)['warnings'] == []
    assert estimate(client, Year=1990)['warnings']
    assert estimate(client, Present_Price=400)['warnings']


@pytest.mark.parametrize('changes', [
    {'Year': 'x'}, {'Year': None}, {'Year': 1989}, {'Year': 2015.5},
    {'Year': date.today().year + 1}, {'Present_Price': 0}, {'Present_Price': 'nan'},
    {'Present_Price': 'inf'}, {'Present_Price': 501}, {'Kms_Driven': -1},
    {'Kms_Driven': 10**9}, {'Fuel_Type': 'Agua'}, {'Fuel_Type': []},
    {'Seller_Type': ''}, {'Transmission': None}, {'Owner': 4}, {'Owner': True},
])
def test_rejects_invalid_values(client, changes):
    response = client.post('/api/predict', json={**CAR, **changes})
    assert response.status_code == 400
    assert response.json['error']


def test_rejects_bad_bodies(client):
    assert client.post('/api/predict', data='x').status_code == 400
    assert client.post('/api/predict', json=[1]).status_code == 400
    assert client.post('/api/predict', json={'Year': 2015}).status_code == 400
    assert client.get('/api/nada').json['error']


def upload(client, content, token='prueba'):
    return client.post('/api/train', data={'file': (io.BytesIO(content), 'datos.csv')},
                       headers={'Authorization': f'Bearer {token}'})


def test_training_is_protected(client, monkeypatch):
    monkeypatch.delenv('TRAIN_TOKEN', raising=False)
    assert upload(client, b'').status_code == 403
    monkeypatch.setenv('TRAIN_TOKEN', 'prueba')
    assert upload(client, b'', token='otra').status_code == 401


def test_training(client, monkeypatch, tmp_path):
    monkeypatch.setenv('TRAIN_TOKEN', 'prueba')
    monkeypatch.setattr(api, 'CUSTOM_DATA', tmp_path / 'custom.csv')
    original = api.predictor
    monkeypatch.setattr(api, 'predictor', original)

    assert upload(client, b'a,b\n1,2\n').status_code == 400
    assert api.predictor is original
    assert list(tmp_path.iterdir()) == []

    assert upload(client, BASE_DATA.read_bytes()).status_code == 200
    assert api.predictor is not original
    assert [f.name for f in tmp_path.iterdir()] == ['custom.csv']
