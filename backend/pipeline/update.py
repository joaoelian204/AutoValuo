"""Downloads the newest tables, checks them, trains and saves.

    python -m pipeline.update              every country
    python -m pipeline.update chile peru   only some

A country is only replaced when its new data passes every check. If something
fails, the last good data stays and the program ends with an error, so GitHub
sends an email.
"""

import gzip
import io
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

from . import bodies, parsers, sources
from .common import ModelNames, brand_key, clean, pretty
from .training import (OLDEST, LayeredModel, add_features, error_summary, errors_by_group, extra_km, hidden_adverts_test,
                       hidden_versions_test, km_slope, typical_km)

ROOT = Path(__file__).parent.parent
COUNTRIES = ROOT / "data" / "countries"
LISTINGS = ROOT / "data" / "listings"
NAMES = Path(__file__).parent / "model_names.json"
CATALOG = ROOT.parent / "frontend-web" / "public" / "data"

ABOUT = {
    "argentina": {"name": "Argentina", "currency": "ARS", "locale": "es-AR", "kind": "table",
                  "sourceName": "DNRPA, tabla de valuación"},
    "brazil": {"name": "Brasil", "currency": "BRL", "locale": "pt-BR", "kind": "table",
               "sourceName": "Tabela FIPE (recopilada por Caique Dourado, CC BY 4.0)"},
    "chile": {"name": "Chile", "currency": "CLP", "locale": "es-CL", "kind": "table",
              "sourceName": "SII, tasación de vehículos"},
    "ecuador": {"name": "Ecuador", "currency": "USD", "locale": "es-EC", "kind": "adverts",
                "sourceName": "Anuncios de Patiotuerca y Autocosmos (J. Stay, ODbL; C. Alcívar, CC BY 4.0)"},
    "peru": {"name": "Perú", "currency": "PEN", "locale": "es-PE", "kind": "table", "fiscal": True,
             "sourceName": "MEF, tabla de valores referenciales"},
}


# The Chilean table is made for a tax and stays below the street. Measured with 701
# adverts of 2023 against the table of that same year (listings/chile.csv.gz):
# how many times the table a car costs, by age. The Argentinian one needs nothing:
# in December 2026 it matched the prices published by the car dealers' chamber.
CHILE_STREET = {1: 1.15, 3: 1.28, 5: 1.38, 8: 1.45, 12: 1.47, 15: 1.50}


# --- names ---------------------------------------------------------------

def load_names() -> ModelNames:
    known = json.loads(NAMES.read_text()) if NAMES.exists() else {}
    return ModelNames((brand, model) for brand, models in known.items() for model in models)


def learn_names(pairs) -> None:
    known = json.loads(NAMES.read_text()) if NAMES.exists() else {}
    for brand, model in pairs:
        known.setdefault(brand, [])
        if model and model not in known[brand]:
            known[brand].append(model)
    NAMES.write_text(json.dumps({b: sorted(m) for b, m in sorted(known.items())}, indent=0) + "\n")


# --- reading -------------------------------------------------------------

def read_country(country: str, folder: Path) -> tuple[pd.DataFrame, dict]:
    if country == "ecuador":
        rows = pd.read_csv(LISTINGS / "ecuador.csv.gz")
        bodies.learn(rows)
        rows["body"] = bodies.fill(rows)
        rows = rows.groupby(["brand", "model"], group_keys=False)[rows.columns.tolist()].apply(without_stray_years)
        return rows.reset_index(drop=True), {"date": "2023-02", "url": "https://www.kaggle.com/datasets/joshuastay/ecuador-used-cars-dataset"}
    found = getattr(sources, country)(folder)
    if country == "chile":
        rows = parsers.chile(found["file"])
        rows["price"] *= np.interp(int(found["date"]) - rows.year, list(CHILE_STREET), list(CHILE_STREET.values()))
        learn_names(rows[["brand", "model"]].drop_duplicates().itertuples(index=False))
        bodies.learn(rows, sure=True)
    elif country == "brazil":
        files = found["file"]
        cars = pd.read_parquet(files["modelos"]).query("tipo_veiculo == 'carro'").merge(
            pd.read_parquet(files["marcas"])[["codigo_marca", "marca"]].drop_duplicates("codigo_marca"))
        learn_names(zip(cars.marca.map(brand_key), cars.primeiro_nome.map(clean)))
        rows = parsers.brazil(files["precos"], files["modelos"], files["marcas"], load_names())
        found["date"] = str(pd.read_parquet(files["precos"], columns=["referencia"]).referencia.max())[:7]
    else:
        rows = getattr(parsers, country)(found["file"], load_names())
    if country == "argentina":
        bodies.learn(rows)
    rows["body"] = bodies.fill(rows, sure=country == "chile")
    return rows, {"date": found["date"], "url": found["url"]}


def without_stray_years(cars: pd.DataFrame) -> pd.DataFrame:
    """One "2010" advert of a car that ended in 2004 is a typing mistake."""
    while len(cars) > 4:
        last, before = cars.year.nlargest(2)
        if last - before < 4:
            break
        cars = cars[cars.year < last]
    return cars


def join_twins(rows: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """In Ecuador, Chevrolet and Suzuki sold the same cars (Forsa, Vitara, Jimny).

    They are learnt together, under the brand with more adverts."""
    both = rows[rows.brand.isin(["CHEVROLET", "SUZUKI"])]
    brands = both.groupby("model").brand.agg(["nunique", lambda b: b.mode().iloc[0]])
    main = brands[brands["nunique"] == 2].iloc[:, 1].to_dict()
    shared = rows.brand.isin(["CHEVROLET", "SUZUKI"]) & rows.model.isin(main)
    rows = rows.assign(brand=rows.model.map(main).where(shared, rows.brand))
    other = {"CHEVROLET": "SUZUKI", "SUZUKI": "CHEVROLET"}
    return rows, {f"{pretty(other[b])}|{pretty(m)}": pretty(b) for m, b in main.items()}


# --- training ------------------------------------------------------------

def read_listings():
    ecuador = pd.read_csv(LISTINGS / "ecuador.csv.gz")
    argentina = pd.read_csv(LISTINGS / "argentina.csv.gz")
    return ecuador, argentina


def table_against_adverts(table: pd.DataFrame, adverts: pd.DataFrame, year: int, usual, slope=None) -> dict:
    """How far real adverts are from the official table, once kilometres count.

    The adverts are older than the table, so their level is matched first: this
    measures whether the table orders and spaces the cars as the street does.
    """
    model = LayeredModel().fit(add_features(table, year - table.year), np.log(table.price))
    cars = add_features(adverts, year - adverts.year)
    rest = np.log(adverts.price) - model.predict(cars)
    exact = table.assign(p=np.log(table.price)).groupby(["brand", "model", "engine", "year"]).p.median()
    found = np.array([exact.get(k, np.nan) for k in zip(cars.brand, cars.model, cars.engine, cars.year)])
    rest = np.where(np.isnan(found), rest, np.log(adverts.price) - found)
    rest = pd.Series(rest - np.median(rest), index=adverts.index)
    own = km_slope(adverts, rest, usual)
    rest = rest - (own if slope is None else slope) * extra_km(adverts, usual).fillna(0)
    return {"slope": own, **error_summary(rest - rest.median())}


def learn_kilometres() -> dict:
    ecuador, argentina = read_listings()
    usual = typical_km(pd.concat([ecuador, argentina]))
    return {"usual": usual, "listings": (ecuador, argentina)}


def train(country: str, rows: pd.DataFrame, info: dict, km: dict) -> dict:
    about = ABOUT[country]
    year = int(info["date"][:4])
    twins = {}
    if about["kind"] == "adverts":
        rows, twins = join_twins(rows)
    target = np.log(rows.price)
    errors, slopes = {}, json.loads((ROOT / "data" / "kilometres.json").read_text())
    if about["kind"] == "adverts":
        cars = add_features(rows, rows.age.clip(upper=OLDEST))
        miss = hidden_adverts_test(cars, target)
        slope = km_slope(rows, pd.Series(miss, index=rows.index), km["usual"])
        extra = slope * extra_km(rows, km["usual"]).fillna(0)
        # The model learns the price at the usual kilometres
        target = target - extra
        miss = hidden_adverts_test(cars, target)
        errors["guessed"] = errors["known"] = error_summary(miss)
        errors["groups"] = errors_by_group(miss, rows.age, cars.groupby("key").price.transform("size"))
        model = LayeredModel(use_versions=True).fit(cars, target)
    else:
        cars = add_features(rows, year - rows.year)
        slope = slopes["argentina"]["slope"] if country == "argentina" else slopes["average"]
        versions = error_summary(hidden_versions_test(cars, target))
        street = {k: slopes["argentina"][k] for k in ("typical", "low", "high")}
        errors["versions"] = versions
        errors["known"] = street
        # Two independent misses add up as the root of the sum of their squares
        together = lambda k: float(np.sign(street[k]) * np.hypot(street[k], versions[k]))
        errors["guessed"] = {k: round(together(k), 4) for k in ("typical", "low", "high")}
        model = LayeredModel().fit(cars, target)
    tree = car_tree(rows, about["kind"])
    for twin, brand in twins.items():
        name, car = twin.split("|")
        if car in tree.get(brand, {}):
            tree.setdefault(name, {})[car] = tree[brand][car]
    return {
        "info": {**about, **info, "year": year, "rows": len(rows), "brands": int(rows.brand.nunique()),
                 "models": int(cars.key.nunique())},
        "model": model.export(), "errors": errors,
        "km": {"slope": round(slope, 4), "usual": km["usual"]},
        "cars": tree, "twins": twins,
        "curves": curves(rows, cars, about["kind"]),
    }


def car_tree(rows: pd.DataFrame, kind: str) -> dict:
    """brand > model > versions, with a price per year in the tables."""
    tree: dict = {}
    if kind == "adverts":
        rows = rows[rows.groupby(["brand", "model"]).price.transform("size") >= 5]
    for (brand, model), group in rows.groupby(["brand", "model"]):
        versions = []
        first, last = int(group.year.min()), int(group.year.max())
        for version, cars in group.groupby("version"):
            if kind == "adverts" and (len(cars) < 4 or version == "ESTANDAR"):
                continue
            versions.append(one_version(version, cars, kind, (first, last)))
        if kind == "adverts":  # every advert of the model, for those who do not know the version
            versions.append(one_version("", group, kind, (first, last)))
        tree.setdefault(pretty(brand), {})[pretty(model)] = versions
    return tree


def one_version(name, cars, kind, span) -> dict:
    def most(column):
        """Most common value; unknown counts too, or one odd advert would speak for all."""
        value = cars[column].astype(object).where(cars[column].notna(), "?").mode().iloc[0]
        return None if value == "?" else value

    engine = most("engine")
    row = {"v": "Estándar" if name == "ESTANDAR" else pretty(name), "engine": None if engine is None else float(engine),
           "fuel": most("fuel"), "gearbox": most("gearbox"), "awd": bool(cars.awd.mean() > 0.5), "body": most("body")}
    if kind == "adverts":
        return {**row, "y": list(span), "n": len(cars)}
    prices = dict(zip(cars.year, cars.price))
    first, last = int(cars.year.min()), int(cars.year.max())
    return {**row, "y": [first, last],
            "p": [round(float(prices[y])) if y in prices else None for y in range(first, last + 1)]}


def fall_inside_models(cars) -> list[float]:
    """Smooth fall with age, comparing each car only with others of its model."""
    inside = lambda values: values - values.groupby(cars.key).transform("mean")
    terms = np.column_stack([inside(cars.age), inside(cars.age ** 2)])
    slope, bend = np.linalg.lstsq(terms, inside(cars.p), rcond=None)[0]
    line = np.exp([slope * age + bend * age ** 2 for age in range(16)])
    return [round(float(v) * 100, 1) for v in np.minimum.accumulate(line)]


def curves(rows, cars, kind) -> dict:
    """Share of the price kept at each age: whole country and main brands."""
    many = rows.brand.value_counts()
    if kind == "adverts":
        young = rows[rows.age <= 16].assign(p=np.log(rows.price), key=cars.key)
        big = {pretty(b): fall_inside_models(young[young.brand == b]) for b in many.index[many >= 400]}
        return {"all": fall_inside_models(young), "brands": big}
    ordered = rows.assign(p=np.log(rows.price)).sort_values(["brand", "model", "version", "year"])
    groups = ordered.groupby(["brand", "model", "version"])
    steps = ordered.assign(step=ordered.p - groups.p.shift(-1), near=groups.year.shift(-1) - ordered.year)
    steps = steps[steps.near.eq(1)]
    steps["age"] = steps.year.max() + 1 - steps.year
    steps = steps[steps.age.between(1, 15)]

    def kept(part, least):
        size = part.groupby("age").step.size().reindex(range(1, 16), fill_value=0)
        yearly = part.groupby("age").step.mean().reindex(range(1, 16))
        yearly = yearly.where(size >= least)
        until = yearly.isna().values.argmax() if yearly.isna().any() else 15
        return [100] + [round(float(v) * 100, 1) for v in np.exp(yearly[:until].cumsum())]

    brands = {}
    for brand in many.index[:30]:
        line = kept(steps[steps.brand == brand], 4)
        if len(line) > 10:
            brands[pretty(brand)] = line
    return {"all": kept(steps, 5), "brands": brands}


# --- checks and saving ----------------------------------------------------

def problems(new: dict, old: dict | None) -> list[str]:
    """Reasons not to publish the new data."""
    found = []
    if new["errors"]["guessed"]["typical"] > 0.25:
        found.append(f"falla demasiado: {new['errors']['guessed']['typical']:.0%}")
    if new["info"]["rows"] < 5000:
        found.append(f"solo trae {new['info']['rows']} precios")
    if old is None:
        return found
    if new["info"]["date"] < old["info"]["date"]:
        found.append("es más antigua que la que ya hay")
    for what in ("rows", "brands", "models"):
        if new["info"][what] < 0.75 * old["info"][what]:
            found.append(f"baja de {old['info'][what]} a {new['info'][what]} ({what})")
    worse = new["errors"]["guessed"]["typical"] / old["errors"]["guessed"]["typical"]
    if worse > 1.2:
        found.append("el modelo nuevo falla más que el anterior")
    if new["info"]["kind"] == "table":
        change = price_change(new, old)
        if change is None or not 0.6 < change < 2.5:
            found.append(f"los mismos carros cambian de precio de forma extraña ({change})")
    return found


def price_change(new: dict, old: dict) -> float | None:
    """Median change of the same version and year between both files."""
    def flat(data):
        return {(b, m, r["v"], r["y"][0] + i): p for b, models in data["cars"].items()
                for m, versions in models.items() for r in versions for i, p in enumerate(r["p"]) if p}
    before, after = flat(old), flat(new)
    both = before.keys() & after.keys()
    return float(np.median([after[k] / before[k] for k in both])) if len(both) > 500 else None


def write_gzip(path: Path, data: dict) -> None:
    """Same data, same bytes: no date inside, so git only sees real changes."""
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
    buffer = io.BytesIO()
    with gzip.GzipFile(fileobj=buffer, mode="wb", mtime=0, filename="") as file:
        file.write(text)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(buffer.getvalue())


def write_catalog() -> None:
    """What the page needs to fill its lists without waiting for the server."""
    CATALOG.mkdir(parents=True, exist_ok=True)
    summary = []
    for path in sorted(COUNTRIES.glob("*.json.gz")):
        with gzip.open(path, "rt", encoding="utf-8") as file:
            data = json.load(file)
        code = path.name.split(".")[0]
        cars = {brand: {model: [[r["v"], *r["y"], r["engine"], r["fuel"], r["gearbox"], int(r["awd"]), r.get("body")]
                                for r in versions] for model, versions in models.items()}
                for brand, models in data["cars"].items()}
        (CATALOG / f"{code}.json").write_text(
            json.dumps(cars, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        summary.append({"code": code, **data["info"], "errors": data["errors"], "curves": data["curves"],
                        "usualKm": data["km"]["usual"], "kmSlope": data["km"]["slope"]})
    (CATALOG / "countries.json").write_text(
        json.dumps(summary, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


def update(country: str, km: dict) -> str:
    path = COUNTRIES / f"{country}.json.gz"
    old = json.loads(gzip.decompress(path.read_bytes())) if path.exists() else None
    with tempfile.TemporaryDirectory() as folder:
        rows, info = read_country(country, Path(folder))
    if country == "argentina":
        measure_kilometres(rows, int(info["date"][:4]), km)
    new = train(country, rows, info, km)
    reasons = problems(new, old)
    if reasons:
        raise ValueError("; ".join(reasons))
    write_gzip(path, new)
    return (f"{country}: datos de {info['date']}, {len(rows)} precios, falla típica "
            f"{new['errors']['known']['typical']:.1%} (sin versión {new['errors']['guessed']['typical']:.1%})")


def measure_kilometres(table: pd.DataFrame, year: int, km: dict) -> None:
    ecuador, adverts = km["listings"]
    argentina = table_against_adverts(table, adverts, year, km["usual"])
    cars = add_features(ecuador, ecuador.age)
    miss = hidden_adverts_test(cars, np.log(ecuador.price), folds=3)
    own = km_slope(ecuador, pd.Series(miss, index=ecuador.index), km["usual"])
    result = {"argentina": {k: round(v, 4) for k, v in argentina.items()}, "ecuador": {"slope": round(own, 4)},
              "average": round((argentina["slope"] + own) / 2, 4)}
    (ROOT / "data" / "kilometres.json").write_text(json.dumps(result, indent=2) + "\n")


# Argentina goes first: its adverts measure what the kilometres weigh
ORDER = ["argentina", "chile", "brazil", "peru", "ecuador"]


def main(wanted: list[str]) -> int:
    km, failed = learn_kilometres(), []
    for country in [c for c in ORDER if not wanted or c in wanted]:
        try:
            print("OK ", update(country, km), flush=True)
        except Exception as error:  # one country must not stop the others
            failed.append(country)
            print("MAL", f"{country}: se quedan los datos anteriores. {type(error).__name__}: {error}", flush=True)
    write_catalog()
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
