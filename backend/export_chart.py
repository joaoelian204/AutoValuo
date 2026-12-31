"""Genera los puntos del gráfico de la página a partir de los datos de entrenamiento.

Uso, después de cambiar los datos:  python export_chart.py
"""

import json
from pathlib import Path

from model import BASE_DATA, CarPricePredictor

OUTPUT = Path(__file__).resolve().parent.parent / 'frontend-web' / 'src' / 'data' / 'sales.json'


def chart_data():
    predictor = CarPricePredictor()
    predictor.train(BASE_DATA)
    df = predictor.read_data(BASE_DATA)
    last_year = int(df['Year'].max())

    # La línea es un auto corriente: precio mediano, gasolina, manual y 5.000 km al año.
    typical = {'Present_Price': float(df['Present_Price'].median()), 'Fuel_Type': 'Petrol',
               'Seller_Type': 'Dealer', 'Transmission': 'Manual', 'Owner': 0}
    line = [round(predictor._estimate({**typical, 'Year': last_year - age, 'Kms_Driven': age * 5000},
                                      last_year) * 100, 1)
            for age in range(last_year - int(df['Year'].min()) + 1)]
    sales = [[last_year - int(row.Year), round(row.Selling_Price / row.Present_Price * 100, 1)]
             for row in df.itertuples()]
    return {'sales': sales, 'line': line}


if __name__ == '__main__':
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(chart_data(), separators=(',', ':')) + '\n')
