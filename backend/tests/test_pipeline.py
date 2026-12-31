"""La actualización automática: leer bien, y no publicar datos malos."""

import copy
import gzip
import json

import numpy as np
import pandas as pd
import pytest

from pipeline import bodies, common, parsers, sources, update
from pipeline.training import OLDEST, LayeredModel, add_features
from predictor import DATA, Country, load_countries

NAMES = common.ModelNames([('TOYOTA', 'COROLLA'), ('FORD', 'F150'), ('KIA', 'RIO')])


@pytest.mark.parametrize('brand,text,expected', [
    ('TOYOTA', 'COROLLA CROSS XEI 2.0', ('COROLLA CROSS', 'XEI 2.0')),
    ('TOYOTA', 'NEW COROLLA LE', ('COROLLA', 'LE')),
    ('FORD', 'F-150 XLT', ('F150', 'XLT')), ('FORD', 'F 150 XLT', ('F150', 'XLT')),
    ('KIA', 'RIO 5 EX', ('RIO', '5 EX')), ('KIA', 'DESCONOCIDO GT', ('DESCONOCIDO', 'GT')),
])
def test_model_families(brand, text, expected):
    assert NAMES.split(brand, text) == expected


@pytest.mark.parametrize('text,engine,fuel,gearbox,awd', [
    ('HILUX 4X4 D/C 2.8 TDI 6 AT', 2.8, 'diesel', 'automatica', True),
    ('RIO 5 EX 1.4L 6MT', 1.4, None, 'manual', False),
    ('PRIUS HYBRID 1.8 CVT', 1.8, 'hibrido', 'automatica', False),
    ('LOBO HATCHBACK 970CC', 1.0, None, None, False),
])
def test_descriptions(text, engine, fuel, gearbox, awd):
    assert (common.read_engine(text), common.read_fuel(text), common.read_gearbox(text),
            common.read_awd(text)) == (engine, fuel, gearbox, awd)


@pytest.mark.parametrize('text,body', [
    ('SEDAN 4 PUERTAS', 'sedan'), ('SEDAN 5 PUERTAS', 'hatchback'), ('PICK-UP CABINA DOBLE', 'pickup'),
    ('TODO TERRENO', 'suv'), ('MODEL X SPYDER', 'cabrio'), ('COROLLA XEI', None),
])
def test_bodies(text, body):
    assert bodies.read_body(text) == body


def test_well_known_cars_have_the_right_body():
    known = bodies.load()
    for brand, model, body in [('TOYOTA', 'HILUX', 'pickup'), ('TOYOTA', 'COROLLA', 'sedan'), ('KIA', 'SPORTAGE', 'suv'),
                               ('KIA', 'PICANTO', 'hatchback'), ('HYUNDAI', 'H1', 'van')]:
        assert known[brand][model] == body, model


def test_argentinian_rows_split_in_two_lines(monkeypatch):
    """El PDF parte los nombres largos y sus precios bajan a la línea siguiente."""
    gap = ' ' * 30
    page = '\n'.join([
        ' ' * 100 + 'Vigencia 01/12/2026',
        'I/N   MTM/FMM   T   Fab Marca Tipo Mod Desc. marca   Desc. Modelo'.ljust(105) + '0Km       2025      2024',
        ('I   13002064 A   130   02   064   TOYOTA      COROLLA XEI 2.0 CVT     SEDAN 4 PUERTAS'.ljust(108)
         + '     20000000  18000000'),
        'N   03453PA  A   034 53    20   PA   TOYOTA   COROLLA CROSS SEG LARGO 1.8',
        (' ' * 80 + 'RURAL').ljust(108) + '     30000000  27000000',
        ('I   99999999 A   999   02   064   IVECO      DAILY      CAMION'.ljust(108) + '     90000000  80000000'),
    ])
    monkeypatch.setattr(parsers.subprocess, 'run', lambda *a, **k: type('R', (), {'stdout': page + gap}))
    rows = parsers.argentina('x.pdf', NAMES)
    assert rows[['model', 'year', 'price']].values.tolist() == [
        ['COROLLA', 2024, 18e6], ['COROLLA', 2025, 20e6],
        ['COROLLA CROSS', 2024, 27e6], ['COROLLA CROSS', 2025, 30e6]]


@pytest.fixture(scope='module')
def chile():
    return json.loads(gzip.decompress((DATA / 'chile.json.gz').read_bytes()))


def test_good_data_passes(chile):
    assert update.problems(chile, chile) == []


@pytest.mark.parametrize('spoil,reason', [
    (lambda d: d['info'].update(rows=900), 'solo trae'),
    (lambda d: d['info'].update(brands=12), 'baja de'),
    (lambda d: d['info'].update(date='2020'), 'más antigua'),
    (lambda d: d['errors']['guessed'].update(typical=0.6), 'falla demasiado'),
])
def test_bad_data_is_not_published(chile, spoil, reason):
    bad = copy.deepcopy(chile)
    spoil(bad)
    assert any(reason in problem for problem in update.problems(bad, chile))


def test_prices_in_another_unit_are_not_published(chile):
    bad = copy.deepcopy(chile)
    for models in bad['cars'].values():
        for rows in models.values():
            for row in rows:
                row['p'] = [p and p / 1000 for p in row['p']]
    assert any('forma extraña' in problem for problem in update.problems(bad, chile))


def test_a_source_that_fails_keeps_the_old_data(monkeypatch, tmp_path, capsys):
    before = (DATA / 'chile.json.gz').read_bytes()
    monkeypatch.setattr(sources, 'chile', lambda folder: (_ for _ in ()).throw(ValueError('la página cambió')))
    monkeypatch.setattr(update, 'write_catalog', lambda: None)
    assert update.main(['chile']) == 1
    assert (DATA / 'chile.json.gz').read_bytes() == before and 'la página cambió' in capsys.readouterr().out


def test_a_web_page_is_not_taken_for_a_file(tmp_path):
    file = tmp_path / 'tabla.pdf'
    file.write_text('<html>Mantenimiento</html>')
    with pytest.raises(ValueError):
        sources.expect(file, b'%PDF')


def test_the_server_calculates_like_scikit_learn():
    """El modelo exportado tiene que dar lo mismo que el entrenado."""
    rows = pd.read_csv(update.LISTINGS / 'ecuador.csv.gz').sample(3000, random_state=0)
    rows, _ = update.join_twins(rows)
    cars = add_features(rows, rows.age.clip(upper=OLDEST))
    model = LayeredModel(trees=60, use_versions=True).fit(cars, np.log(rows.price))
    country: Country = load_countries()['ecuador']
    country.model = json.loads(json.dumps(model.export()))
    some = cars.sample(200, random_state=1)
    ours = [country._learned(c.key, c.brand, c.version, {
        'engine': None if np.isnan(c.engine) else c.engine, 'fuel': c.fuel, 'gearbox': c.gearbox, 'awd': c.awd,
    }, c.age) for c in some.itertuples()]
    assert np.abs(model.predict(some).values - ours).max() < 0.006


def test_a_stray_year_is_dropped():
    cars = pd.DataFrame({'year': [1998, 1999, 2001, 2002, 2004, 2010]})
    assert update.without_stray_years(cars).year.max() == 2004


def test_listings_have_no_personal_data():
    for file in update.LISTINGS.glob('*.csv.gz'):
        columns = set(pd.read_csv(file, nrows=1).columns)
        assert not columns & {'seller_id', 'seller_nickname', 'placa', 'title', 'enlace'}, file.name
