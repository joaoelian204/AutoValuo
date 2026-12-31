"""API de valoración de vehículos usados en Latinoamérica."""

import math
import os
from datetime import date

from flask import Flask, jsonify, request
from flask_cors import CORS
from werkzeug.exceptions import HTTPException

from predictor import CarNotFound, load_countries

MAX_KM = 1_000_000
FUELS = ('gasolina', 'diesel', 'hibrido', 'electrico')
GEARBOXES = ('manual', 'automatica')

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 64 * 1024
CORS(app)

countries = load_countries()


class InvalidCar(ValueError):
    """Los datos del vehículo no son válidos."""


def read_whole(data, field, label, low, high):
    value = data.get(field)
    try:
        if isinstance(value, bool):
            raise ValueError
        number = float(value)
        if not math.isfinite(number) or not number.is_integer():
            raise ValueError
    except (TypeError, ValueError):
        raise InvalidCar(f'{label} debe ser un número entero') from None
    if not low <= number <= high:
        raise InvalidCar(f'{label} debe estar entre {low} y {high}')
    return int(number)


def read_text(data, field, label, required=True):
    value = data.get(field)
    if value in (None, '') and not required:
        return None
    if not isinstance(value, str) or not value.strip() or len(value) > 120:
        raise InvalidCar(f'Falta {label}' if value in (None, '') else f'{label} no es válido')
    return value.strip()


def read_option(data, field, label, options):
    value = data.get(field)
    if value in (None, ''):
        return None
    if value not in options:
        raise InvalidCar(f'{label} no es válido')
    return value


def read_car(data, today):
    """Comprueba la petición y devuelve el país y el vehículo."""
    if not isinstance(data, dict):
        raise InvalidCar('Envía los datos del vehículo en formato JSON')
    country = countries.get(read_text(data, 'country', 'el país'))
    if country is None:
        raise InvalidCar('Todavía no tenemos datos de ese país')
    return country, {
        'brand': read_text(data, 'brand', 'la marca'),
        'model': read_text(data, 'model', 'el modelo'),
        'version': read_text(data, 'version', 'la versión', required=False),
        'year': read_whole(data, 'year', 'El año', 1950, today.year + 1),
        'km': read_whole(data, 'km', 'El kilometraje', 0, MAX_KM),
        'fuel': read_option(data, 'fuel', 'El combustible', FUELS),
        'gearbox': read_option(data, 'gearbox', 'La transmisión', GEARBOXES),
    }


@app.get('/api/health')
def health_check():
    return jsonify({'status': 'ok', 'countries': sorted(countries)})


@app.get('/api/countries')
def list_countries():
    return jsonify([{'code': code, **country.info, 'errors': country.errors}
                    for code, country in countries.items()])


@app.post('/api/predict')
def predict():
    today = date.today()
    try:
        country, car = read_car(request.get_json(silent=True), today)
        result = country.predict(car, today)
    except CarNotFound as error:
        return jsonify({'error': str(error)}), 404
    except InvalidCar as error:
        return jsonify({'error': str(error)}), 400
    info = country.info
    return jsonify({**result, 'currency': info['currency'], 'dataDate': info['date'],
                    'vehicleAge': max(today.year - car['year'], 0)})


@app.errorhandler(HTTPException)
def http_error(error):
    return jsonify({'error': error.description}), error.code


@app.errorhandler(Exception)
def unexpected_error(error):
    # El detalle queda en el registro del servidor, no en la respuesta.
    app.logger.exception('Error inesperado')
    return jsonify({'error': 'Error interno del servidor'}), 500


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=int(os.environ.get('PORT', 5000)),
            debug=os.environ.get('FLASK_DEBUG') == '1')
