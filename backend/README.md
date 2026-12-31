# API de AutoValúo

Los precios se envían y se reciben **en miles**: `9.85` son 9.850.

## `GET /api/health`

Dice si el servidor está listo.

## `POST /api/predict`

```bash
curl -X POST http://localhost:5000/api/predict \
  -H "Content-Type: application/json" \
  -d '{"Year": 2015, "Present_Price": 9.85, "Kms_Driven": 6900, "Fuel_Type": "Petrol",
       "Seller_Type": "Dealer", "Transmission": "Manual", "Owner": 0}'
```

| Campo | Valores |
| --- | --- |
| `Year` | de 1990 al año actual |
| `Present_Price` | precio de nuevo, mayor que 0 y hasta 500 |
| `Kms_Driven` | de 0 a 1.000.000 |
| `Fuel_Type` | `Petrol`, `Diesel`, `CNG` |
| `Seller_Type` | `Dealer`, `Individual` |
| `Transmission` | `Manual`, `Automatic` |
| `Owner` | dueños anteriores, de 0 a 3 (3 significa tres o más) |

Devuelve:

- `estimatedPrice` y `priceRange`: precio estimado y rango.
- `projection`: valor de hoy y de los cinco años siguientes, con 12.000 km más cada año.
- `factors`: cuánto baja el precio por tipo de auto y venta (`type`), edad, kilómetros y dueños.
- `details`: edad, parte del precio de nuevo que conserva y nivel de kilometraje.
- `confidence` (R² × 100) y `typicalError` (error típico en %): calidad general del modelo, no de este auto.
- `warnings`: avisos cuando el auto se sale de lo que hay en los datos.

Si algo no es válido responde `400` con `{"error": "..."}`.

## `GET /api/model-info`

Datos y resultados del modelo.

## `POST /api/train`

Reentrena con otro CSV que tenga las mismas columnas que `data/car_prediction_data.csv`. Está desactivado salvo que el servidor tenga la variable `TRAIN_TOKEN`:

```bash
curl -X POST http://localhost:5000/api/train \
  -H "Authorization: Bearer $TRAIN_TOKEN" -F "file=@datos.csv"
```

Si el archivo no sirve, el modelo actual sigue funcionando.
