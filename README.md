# AutoValúo

Calcula cuánto vale un auto usado en Argentina, Brasil, Chile, Ecuador y Perú. Se elige país, marca, modelo, año y kilómetros, y el precio aparece pintado en el parabrisas, con un rango, una explicación de cómo se llegó a él y una estimación de los próximos cinco años. El dibujo cambia con el tipo de auto (sedán, hatchback, SUV, camioneta, van, coupé o descapotable) y lleva el emblema de su marca.

<p align="center">
  <img src="docs/demo.gif" alt="Se llenan los datos de un auto y el precio aparece en el parabrisas" width="100%" />
</p>

<p align="center">
  <a href="https://valora-auto.vercel.app/"><b>Ver la demo en vivo</b></a>
</p>

> La demo usa un servidor gratuito que se duerme cuando nadie lo usa. El primer cálculo puede tardar cerca de un minuto.

## Cómo se ve

| Precio en el parabrisas | Cómo funciona el modelo |
| :---: | :---: |
| <img src="docs/precio.png" alt="Un Chevrolet Sail 2017 con $10.900 pintado en el parabrisas y el formulario al lado"> | <img src="docs/modelo.png" alt="Cinco pasos: el auto se va armando desde el plano hasta tener precio"> |

<p align="center">
  <img src="docs/paises.png" alt="Datos de Ecuador: 13.805 anuncios, 89 marcas y la curva de cuánto valor conserva un auto" width="66%">
</p>

<p align="center">
  <img src="docs/movil-precio.png" alt="El precio en un teléfono" width="30%">
  <img src="docs/movil-resultado.png" alt="El rango y los avisos en un teléfono" width="30%">
  <img src="docs/movil-modelo.png" alt="La explicación del modelo en un teléfono" width="30%">
</p>

## Tecnología

- **Página:** Vue 3, TypeScript y Vite
- **API:** Python y Flask
- **Entrenamiento:** pandas y scikit-learn, automatizado con GitHub Actions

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

Cada país tiene su propio modelo, entrenado con sus precios y en su moneda:

1. **Marca, modelo, versión y año.** Si la versión está en la tabla del país, se parte de ese precio. Si no se sabe, la estima un modelo de árboles de decisión con refuerzo de gradiente (`HistGradientBoostingRegressor`) junto con las demás versiones de ese auto.
2. **Kilómetros.** El precio sube o baja según se aparte de lo normal a esa edad.
3. **Próximos años.** Combina lo que aprendió el modelo con la caída habitual de esa marca en el país.

El modelo se guarda como datos (`backend/data/countries/`), así que el servidor calcula sin instalar pandas ni scikit-learn y arranca antes.

### Datos

| País | Fuente | Fecha | Datos | Se renueva sola |
| --- | --- | --- | --- | --- |
| Argentina | [DNRPA](https://www.dnrpa.gov.ar/), tabla de valuación | dic. 2026 | 43.644 precios | sí |
| Brasil | Tabla FIPE, [recopilada en Kaggle](https://www.kaggle.com/datasets/caiquedourado/fipe-ficha-tecnica-veiculos) (CC BY 4.0) | oct. 2026 | 26.650 precios | sí |
| Chile | [SII](https://www.sii.cl/), tasación de vehículos | 2026 | 47.774 precios | sí |
| Perú | [MEF](https://www.gob.pe/mef), valores referenciales | 2026 | 41.943 precios | sí |
| Ecuador | Anuncios de Patiotuerca y Autocosmos ([J. Stay](https://www.kaggle.com/joshuastay), ODbL, y [C. Alcívar](https://zenodo.org/records/7332611), CC BY 4.0) | feb. 2023 | 13.805 anuncios | no |

El peso de los kilómetros y el error se miden también con 7.708 [anuncios de Argentina](https://www.kaggle.com/datasets/arielras/cars-publications-prices-mercadolibrearg) (MIT, 2024) y 701 [anuncios de Mazda en Chile](https://www.kaggle.com/datasets/pabloarriagadaojeda/mazda-vehicles-posted-on-chileautoscl) (CC0, 2023). Los archivos de `backend/data/listings/` están limpios: no llevan placas ni datos de vendedores. El de Ecuador se comparte con la licencia ODbL de su origen.

### Cuánto falla

Se comprueba con autos que el modelo no ha visto. Es el error de la mitad de los casos (mediana):

| Prueba | Resultado |
| --- | --- |
| Ecuador, frente a anuncios escondidos | 7,3 % (de 6 % en autos corrientes a 20 % en los de más de 20 años con pocos anuncios) |
| Argentina, tabla y kilómetros frente a anuncios reales | 15 % |
| Versiones escondidas de la tabla | Argentina 7 %, Chile 8,5 %, Brasil 10 %, Perú 11 % |

En Brasil, Chile y Perú no hay anuncios de uso libre suficientes, así que la página muestra el margen medido en Argentina.

También se comparó con 36 precios publicados en internet (diciembre de 2026, salvo los de Ecuador, que no muestran fecha): 29 cayeron dentro del rango que enseña la página. Es una muestra pequeña, buena como control y no como medida exacta.

### Límites

- Es una orientación, no un avalúo oficial: no conoce choques, mantenimiento ni extras.
- Ecuador no publica una tabla. Se usan anuncios de 2022 y 2023, comparando autos de la misma edad.
- Las tablas de Chile y Perú son para impuestos. La de Chile se ajusta con los anuncios de Mazda; la de Perú solo cubre los tres últimos años de fabricación.
- Los anuncios dicen lo que se pide, no lo que se paga. Los precios exagerados casi no cuentan al entrenar.
- Fuera de Ecuador no hay autos anteriores a 1995.

## Actualización automática

El día 6 de cada mes, [un proceso de GitHub Actions](.github/workflows/actualizar-datos.yml) busca tablas nuevas, vuelve a entrenar y pasa las pruebas. Si un país trae pocos datos, precios extraños o un error mayor que antes, conserva los anteriores y GitHub avisa por correo. También se puede lanzar a mano desde la pestaña **Actions**, o en local:

```bash
cd backend
pip install -r requirements-dev.txt   # y el programa pdftotext (paquete poppler-utils)
python -m pipeline.update             # o solo algunos: python -m pipeline.update chile peru
```

GitHub pausa los procesos programados si el repositorio pasa 60 días sin cambios; se reactivan con un botón en esa misma pestaña.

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
├── predictor.py    cálculo del precio
├── pipeline/       descarga, limpieza y entrenamiento
├── data/           precios y modelo de cada país
└── tests/          pruebas
frontend-web/
├── public/data/    marcas, modelos y versiones de cada país
└── src/
    ├── components/ auto, formulario, resultado y secciones
    ├── lib/        países, comprobaciones, formato y animaciones
    ├── services/   comunicación con el API
    └── config/     dirección del API y enlaces
```

Las rutas del API están en [backend/README.md](backend/README.md).

## Publicación

Al subir cambios a `main`, Vercel publica la página. El API está en Render y se configura con `render.yaml`. La dirección del API se define en `frontend-web/.env.production`.

## Emblemas

Los emblemas vienen de [Simple Icons](https://simpleicons.org/) (CC0) y solo identifican el auto elegido. Las marcas pertenecen a sus dueños, sin relación con este proyecto. Las que no están en esa colección aparecen con su nombre.

## Licencia

[MIT](LICENSE)
