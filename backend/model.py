"""Modelo que estima cuánto vale un vehículo usado.

No predice el precio directamente, sino qué parte de su precio de nuevo conserva.
Así un auto de 15.000 y otro de 90.000 se tratan con la misma regla y el resultado
no se queda pegado al precio máximo que aparece en los datos.
"""

from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import RidgeCV
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import KFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

DATA_DIR = Path(__file__).resolve().parent / 'data'
BASE_DATA = DATA_DIR / 'car_prediction_data.csv'
# Si alguien reentrena con /api/train, su archivo se guarda aquí y tiene prioridad.
CUSTOM_DATA = DATA_DIR / 'custom_training_data.csv'

FUELS = ('Petrol', 'Diesel', 'CNG')
SELLERS = ('Dealer', 'Individual')
TRANSMISSIONS = ('Manual', 'Automatic')

REQUIRED_COLUMNS = ['Year', 'Selling_Price', 'Present_Price', 'Kms_Driven',
                    'Fuel_Type', 'Seller_Type', 'Transmission', 'Owner']
FEATURES = ['Vehicle_Age', 'Kms_Log', 'Owner', 'Price_Log', 'Fuel_Diesel',
            'Fuel_CNG', 'Seller_Individual', 'Transmission_Manual']

MIN_ROWS = 50
KMS_PER_YEAR = 12000  # uso anual que se supone al proyectar los próximos años


class CarPricePredictor:
    def __init__(self):
        self.pipeline = None
        self.metrics = {}
        self.limits = {}
        self.residual_range = (0.0, 0.0)

    def is_trained(self):
        return self.pipeline is not None

    def load_default(self):
        """Entrena con los datos propios si existen; si no, con los del proyecto."""
        self.train(CUSTOM_DATA if CUSTOM_DATA.exists() else BASE_DATA)

    @staticmethod
    def read_data(path):
        """Lee y comprueba un CSV. Lanza ValueError si no sirve para entrenar."""
        try:
            df = pd.read_csv(path)
        except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError) as error:
            raise ValueError('El archivo no es un CSV válido') from error

        missing = [column for column in REQUIRED_COLUMNS if column not in df.columns]
        if missing:
            raise ValueError(f"Faltan columnas: {', '.join(missing)}")

        df = df.drop_duplicates()
        for column in ('Year', 'Selling_Price', 'Present_Price', 'Kms_Driven', 'Owner'):
            df[column] = pd.to_numeric(df[column], errors='coerce')
        df = df.replace([np.inf, -np.inf], np.nan).dropna(subset=REQUIRED_COLUMNS)
        df = df[(df['Selling_Price'] > 0) & (df['Present_Price'] > 0)
                & (df['Kms_Driven'] >= 0)
                & df['Fuel_Type'].isin(FUELS)
                & df['Seller_Type'].isin(SELLERS)
                & df['Transmission'].isin(TRANSMISSIONS)]

        if len(df) < MIN_ROWS:
            raise ValueError(f'Hacen falta al menos {MIN_ROWS} filas válidas')
        return df.reset_index(drop=True)

    def _features(self, df, reference_year):
        low, high = self.limits['price']
        return pd.DataFrame({
            'Vehicle_Age': reference_year - df['Year'],
            'Kms_Log': np.log1p(df['Kms_Driven'] / 10000),
            'Owner': df['Owner'].clip(upper=3),
            # Fuera de los precios conocidos se mantiene el comportamiento del borde.
            'Price_Log': np.log(df['Present_Price'].clip(low, high)),
            'Fuel_Diesel': df['Fuel_Type'] == 'Diesel',
            'Fuel_CNG': df['Fuel_Type'] == 'CNG',
            'Seller_Individual': df['Seller_Type'] == 'Individual',
            'Transmission_Manual': df['Transmission'] == 'Manual',
        }, columns=FEATURES).astype(float)

    def train(self, path):
        df = self.read_data(path)

        # La edad se cuenta desde el último año de los datos, que es cuando se vendieron.
        # Contarla desde hoy haría creer al modelo que un auto de 10 años está recién salido.
        reference_year = int(df['Year'].max())
        self.limits = {
            'age': int(reference_year - df['Year'].min()),
            'kms': int(df['Kms_Driven'].max()),
            'price': (float(df['Present_Price'].min()), float(df['Present_Price'].max())),
        }

        features = self._features(df, reference_year)
        kept_value = np.log(df['Selling_Price'] / df['Present_Price'])
        pipeline = make_pipeline(StandardScaler(), RidgeCV(np.logspace(-2, 2, 9)))

        # Cada venta se evalúa con un modelo que no la ha visto.
        folds = KFold(n_splits=5, shuffle=True, random_state=42)
        predicted_log = cross_val_predict(pipeline, features, kept_value, cv=folds)
        predicted = np.exp(predicted_log) * df['Present_Price']
        real = df['Selling_Price']

        self.residual_range = tuple(np.quantile(kept_value - predicted_log, [0.1, 0.9]))
        self.metrics = {
            'mae': float(mean_absolute_error(real, predicted)),
            'rmse': float(np.sqrt(mean_squared_error(real, predicted))),
            'r2_score': float(r2_score(real, predicted)),
            'typical_error': float(np.median(np.abs(predicted - real) / real)),
            'samples': len(df),
            'data_year': reference_year,
        }
        self.pipeline = pipeline.fit(features, kept_value)
        return self.metrics

    def _estimate(self, car, current_year):
        features = self._features(pd.DataFrame([car]), current_year)
        kept = float(np.exp(self.pipeline.predict(features)[0]))
        # Un usado no vale más que el mismo auto nuevo.
        return min(kept, 1.0)

    def predict(self, car, current_year=None):
        """Devuelve precio, rango y proyección, en las mismas unidades que Present_Price."""
        if not self.is_trained():
            raise RuntimeError('El modelo no está entrenado')

        current_year = current_year or date.today().year
        price = car['Present_Price']
        kept = self._estimate(car, current_year)
        low, high = (min(kept * float(np.exp(r)), 1.0) for r in self.residual_range)

        projection = []
        for years in range(6):
            future = {**car, 'Kms_Driven': car['Kms_Driven'] + years * KMS_PER_YEAR}
            projection.append({
                'year': current_year + years,
                'price': self._estimate(future, current_year + years) * price,
            })

        return {
            'price': kept * price,
            'min': low * price,
            'max': high * price,
            'kept': kept,
            'projection': projection,
            'factors': self._factors(car, kept, current_year),
            'warnings': self._warnings(car, current_year),
        }

    def _factors(self, car, kept, current_year):
        """Reparte la bajada de precio entre los datos del auto.

        Parte del mismo auto recién estrenado y le suma edad, kilómetros y dueños, uno a uno.
        Las cantidades suman exactamente la diferencia entre el precio de nuevo y el estimado.
        """
        step = {**car, 'Year': current_year, 'Kms_Driven': 0, 'Owner': 0}
        factors, previous = [], 1.0
        for key, field in (('type', None), ('age', 'Year'), ('kms', 'Kms_Driven'), ('owners', 'Owner')):
            if field:
                step[field] = car[field]
            current = kept if key == 'owners' else self._estimate(step, current_year)
            factors.append({'key': key, 'amount': (current - previous) * car['Present_Price']})
            previous = current
        return factors

    def _warnings(self, car, current_year):
        """Avisa cuando el auto se sale de lo que hay en los datos."""
        warnings = []
        if current_year - car['Year'] > self.limits['age']:
            warnings.append(f"Los datos no tienen autos de más de {self.limits['age']} años.")
        if car['Kms_Driven'] > self.limits['kms']:
            warnings.append('El kilometraje es mayor que el de cualquier auto de los datos.')
        if car['Present_Price'] > self.limits['price'][1]:
            warnings.append('El precio de nuevo es mayor que el de cualquier auto de los datos.')
        return warnings

    def info(self):
        return {
            'algorithm': 'Ridge sobre el valor conservado',
            'n_features': len(FEATURES),
            'feature_names': FEATURES,
            'metrics': self.metrics,
            'trained': self.is_trained(),
        }
