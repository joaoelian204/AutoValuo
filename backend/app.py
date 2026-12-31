"""API de valoración de vehículos usados."""

import hmac
import math
import os
import tempfile
from datetime import date
from pathlib import Path

from flask import Flask, jsonify, request
from flask_cors import CORS
from werkzeug.exceptions import HTTPException

from model import CUSTOM_DATA, FUELS, SELLERS, TRANSMISSIONS, CarPricePredictor

MIN_YEAR = 1990
MAX_PRICE = 500  # en miles
MAX_KMS = 1_000_000

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 2 * 1024 * 1024
CORS(app)

predictor = CarPricePredictor()
predictor.load_default()


class InvalidCar(ValueError):
    """Los datos del vehículo no son válidos."""


def read_number(data, field, whole=False):
    value = data[field]
    try:
        if isinstance(value, bool):
            raise ValueError
        number = float(value)
        if not math.isfinite(number) or (whole and not number.is_integer()):
            raise ValueError
    except (TypeError, ValueError):
        raise InvalidCar(f'El campo {field} debe ser un número válido') from None
    return int(number) if whole else number


def read_car(data, current_year):
    """Comprueba la petición y devuelve solo los campos que usa el modelo."""
    if not isinstance(data, dict):
        raise InvalidCar('Envía los datos del vehículo en formato JSON')

    for field in ('Year', 'Present_Price', 'Kms_Driven', 'Fuel_Type',
                  'Seller_Type', 'Transmission', 'Owner'):
        if field not in data:
            raise InvalidCar(f'Falta el campo requerido: {field}')

    car = {
        'Year': read_number(data, 'Year', whole=True),
        'Present_Price': read_number(data, 'Present_Price'),
        'Kms_Driven': read_number(data, 'Kms_Driven', whole=True),
        'Owner': read_number(data, 'Owner', whole=True),
        'Fuel_Type': data['Fuel_Type'],
        'Seller_Type': data['Seller_Type'],
        'Transmission': data['Transmission'],
    }

    if not MIN_YEAR <= car['Year'] <= current_year:
        raise InvalidCar(f'El año debe estar entre {MIN_YEAR} y {current_year}')
    if not 0 < car['Present_Price'] <= MAX_PRICE:
        raise InvalidCar(f'El precio debe ser mayor a 0 y de {MAX_PRICE} mil como máximo')
    if not 0 <= car['Kms_Driven'] <= MAX_KMS:
        raise InvalidCar(f'El kilometraje debe estar entre 0 y {MAX_KMS}')
    if car['Fuel_Type'] not in FUELS:
        raise InvalidCar('Tipo de combustible inválido')
    if car['Seller_Type'] not in SELLERS:
        raise InvalidCar('Tipo de vendedor inválido')
    if car['Transmission'] not in TRANSMISSIONS:
        raise InvalidCar('Tipo de transmisión inválido')
    if car['Owner'] not in (0, 1, 2, 3):
        raise InvalidCar('Número de dueños inválido')
    return car


@app.get('/api/health')
def health_check():
    return jsonify({
        'status': 'ok',
        'message': 'Backend de valoración de vehículos funcionando correctamente',
        'model_trained': predictor.is_trained(),
    })


@app.post('/api/predict')
def predict():
    current_year = date.today().year
    try:
        car = read_car(request.get_json(silent=True), current_year)
    except InvalidCar as error:
        return jsonify({'error': str(error)}), 400

    result = predictor.predict(car, current_year)
    metrics = predictor.metrics
    return jsonify({
        'estimatedPrice': round(result['price'], 3),
        'priceRange': {'min': round(result['min'], 3), 'max': round(result['max'], 3)},
        'confidence': round(max(metrics['r2_score'], 0) * 100, 2),
        'typicalError': round(metrics['typical_error'] * 100, 1),
        'message': 'Estimación orientativa' if result['warnings'] else 'Estimación basada en ventas parecidas',
        'warnings': result['warnings'],
        'projection': [{'year': p['year'], 'price': round(p['price'], 3)}
                       for p in result['projection']],
        'factors': [{'key': f['key'], 'amount': round(f['amount'], 3)}
                    for f in result['factors']],
        'details': {
            'vehicleAge': current_year - car['Year'],
            'depreciationFactor': round(result['kept'], 4),
            'mileageCategory': categorize_mileage(car['Kms_Driven']),
        },
    })


@app.get('/api/model-info')
def model_info():
    return jsonify({'trained': predictor.is_trained(), 'info': predictor.info()})


@app.post('/api/train')
def train_model():
    """Reentrena con otro CSV. Solo funciona si el servidor tiene TRAIN_TOKEN."""
    global predictor

    token = os.environ.get('TRAIN_TOKEN', '')
    if not token:
        return jsonify({'error': 'El entrenamiento está desactivado en este servidor'}), 403
    sent = request.headers.get('Authorization', '').removeprefix('Bearer ')
    if not hmac.compare_digest(sent.encode(), token.encode()):
        return jsonify({'error': 'No autorizado'}), 401

    file = request.files.get('file')
    if file is None or not file.filename:
        return jsonify({'error': 'No se proporcionó archivo de datos'}), 400

    # Se entrena aparte: si el archivo no sirve, el modelo actual sigue intacto.
    handle, name = tempfile.mkstemp(suffix='.csv', dir=CUSTOM_DATA.parent)
    os.close(handle)
    temporary = Path(name)
    try:
        file.save(temporary)
        candidate = CarPricePredictor()
        metrics = candidate.train(temporary)
        temporary.replace(CUSTOM_DATA)
    except ValueError as error:
        return jsonify({'error': str(error)}), 400
    finally:
        temporary.unlink(missing_ok=True)

    predictor = candidate
    return jsonify({'message': 'Modelo entrenado exitosamente', 'metrics': metrics})


@app.errorhandler(HTTPException)
def http_error(error):
    return jsonify({'error': error.description}), error.code


@app.errorhandler(Exception)
def unexpected_error(error):
    # El detalle queda en el registro del servidor, no en la respuesta.
    app.logger.exception('Error inesperado')
    return jsonify({'error': 'Error interno del servidor'}), 500


def categorize_mileage(kms):
    if kms < 30000:
        return 'Bajo'
    if kms < 80000:
        return 'Medio'
    if kms < 150000:
        return 'Alto'
    return 'Muy alto'


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=int(os.environ.get('PORT', 5000)),
            debug=os.environ.get('FLASK_DEBUG') == '1')
