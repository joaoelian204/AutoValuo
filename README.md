# AutoValúo

Calcula cuánto vale un auto usado a partir de su año, kilometraje, precio de nuevo y otros datos. El precio aparece pintado en el parabrisas, con un rango, una explicación de qué lo hace bajar y una estimación de los próximos cinco años.

<p align="center">
  <img src="docs/demo.gif" alt="Se llenan los datos de un auto y el precio aparece en el parabrisas" width="100%" />
</p>

<p align="center">
  <a href="https://valora-auto.vercel.app/"><b>Ver la demo en vivo</b></a>
</p>

> La demo usa un servidor gratuito que se duerme cuando nadie lo usa. El primer cálculo puede tardar cerca de un minuto.

## Tecnología

- **Página:** Vue 3, TypeScript y Vite
- **API:** Python, Flask y scikit-learn

## Ejecutarlo

Con Docker, desde la carpeta del proyecto:

```bash
docker compose up --build
```

Abre http://localhost:8080.

Sin Docker hacen falta Python 3.11 y Node 22.12 o superiores, y dos terminales:

```bash
# Terminal 1: API en http://localhost:5000
npm run install:backend
npm run dev:backend
```

```bash
# Terminal 2: página en http://localhost:5173
npm run install:all
npm run dev:frontend
```

## Cómo calcula el precio

El modelo (una regresión Ridge) no predice el precio directamente. Predice **qué parte de su precio de nuevo conserva el auto**, y así sirve igual para uno de 15.000 que para uno de 90.000.

Se entrena en un momento al arrancar, con las 299 ventas distintas de `backend/data/car_prediction_data.csv`. Resultados con validación cruzada de 5 partes, donde cada venta se evalúa con un modelo que no la ha visto:

| Medida | Resultado |
| --- | --- |
| R² | 0,969 |
| Error típico (mediana) | 11,4 % del precio |

El rango que se muestra es el que dejó dentro a 8 de cada 10 ventas en esas pruebas.

La página muestra las ventas y la línea que aprendió el modelo. Si cambias los datos, vuelve a generar ese gráfico:

```bash
cd backend && python export_chart.py
```

### Límites

- Las ventas son de la India y llegan hasta 2018. El resultado orienta, no es un avalúo oficial.
- No conoce la marca, el modelo ni el estado del auto.
- Casi todas las ventas de particulares son de motos, así que la diferencia entre particular y concesionario es poco segura.
- La página avisa cuando el auto se sale de lo que hay en los datos.

## Pruebas

```bash
pip install -r backend/requirements-dev.txt
npm run test:backend
npm run build:frontend
```

## Carpetas

```text
backend/
├── app.py          rutas del API y comprobación de datos
├── model.py        entrenamiento y cálculo del precio
├── data/           ventas con las que aprende
├── export_chart.py genera los puntos del gráfico de la página
└── tests/          pruebas
frontend-web/src/
├── components/     auto, formulario, resultado y secciones
├── data/           puntos del gráfico
├── lib/            opciones, comprobaciones, formato y animaciones
├── services/       comunicación con el API
└── config/         dirección del API y enlaces
```

Las rutas del API están en [backend/README.md](backend/README.md).

## Publicación

Al subir cambios a `main`, Vercel publica la página. El API está en Render y se configura con `render.yaml`. La dirección del API se define en `frontend-web/.env.production`.

## Licencia

[MIT](LICENSE)
