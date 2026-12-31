# API de AutoValúo

Los precios van en la moneda del país.

## `GET /api/health`

Dice si el servidor está listo y qué países tiene.

## `GET /api/countries`

Fuente, fecha, cantidad de datos y error medido de cada país.

## `POST /api/predict`

```bash
curl -X POST http://localhost:5000/api/predict \
  -H "Content-Type: application/json" \
  -d '{"country": "ecuador", "brand": "Chevrolet", "model": "Sail", "year": 2017, "km": 90000}'
```

| Campo | Valores |
| --- | --- |
| `country` | `argentina`, `brazil`, `chile`, `ecuador`, `peru` |
| `brand`, `model`, `year` | los de `frontend-web/public/data/<país>.json` |
| `km` | de 0 a 1.000.000 |
| `version` | opcional; mejora el resultado |
| `gearbox` | opcional: `manual`, `automatica` |
| `fuel` | opcional: `gasolina`, `diesel`, `hibrido`, `electrico` |

Devuelve:

- `estimatedPrice`, `priceRange` y `currency`: precio, rango y moneda.
- `typicalError`: cuánto suele fallar, en %.
- `basis`: de dónde sale (`table`, `model` o `adverts`) y con cuántos datos.
- `steps`: precio del año más nuevo y cuánto cambia por los años y por los kilómetros, en %.
- `projection`: valor de hoy y de los cinco años siguientes, con 12.000 km más cada año. Vacía en Perú.
- `usualKm`, `vehicleAge`, `dataDate` y `warnings`.

Si algo no es válido responde `400`, y `404` si ese auto no está en los datos, con `{"error": "..."}`.

## Reentrenar

No hay una ruta para entrenar: lo hace `python -m pipeline.update`. `data/car_prediction_data.csv` son las ventas de la primera versión del proyecto; se conservan, pero ya no se usan.
