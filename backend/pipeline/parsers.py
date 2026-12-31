"""One reader per source. Each takes the downloaded file and returns clean rows."""

import re
import subprocess

import pandas as pd

from .bodies import CHILE, ECUADOR, read_body
from .common import (COLUMNS, ModelNames, brand_key, clean, finish, one_spelling, read_awd, read_engine, read_fuel,
                     read_gearbox)

BODIES = (r"(SEDAN \d PUERTAS|SEDAN|RURAL [\d/]+ PUERTAS|RURAL|COUPE|PICK-UP CABINA \S+( \S+)?|PICK-UP|PICK UP|TODO TERRENO|FAMILIAR|"
          r"CONVERTIBLE|DESCAPOTABLE|LIMUSINA|MICROCOUPE|HATCHBACK|FURGONETA|FURGON|UTILITARIO|CABRIOLET|ROADSTER)")


def chile(path) -> pd.DataFrame:
    """SII, tasación fiscal de vehículos livianos (Excel)."""
    raw = pd.read_excel(path, header=None, engine="calamine")
    head = raw.notna().sum(axis=1).gt(8).idxmax()
    raw.columns = [clean(c) for c in raw.loc[head]]
    raw = raw.loc[head + 1:]
    raw = raw[raw["TIPO"].map(clean).isin(
        ["SUV", "SEDAN", "HATCHBACK", "CAMIONETA", "VAN", "COUPE", "CABRIOLET"])]
    value = next(c for c in raw.columns if c.startswith("TASACION"))
    fuel = raw["COMBUSTIBLE"].map(clean)
    out = pd.DataFrame({
        "brand": raw["MARCA"].map(brand_key),
        "model": raw["MODELO"].map(clean),
        "version": raw["VERSION"].map(clean),
        "year": raw["ANO"],
        "price": raw[value],
        "engine": (pd.to_numeric(raw["CILINDRADA (CC)"], errors="coerce") / 1000).round(1),
        "fuel": fuel.map(lambda f: "diesel" if f == "DIESEL" else "electrico" if f == "ELECTRICO"
                         else "hibrido" if f.startswith("HIBRIDO") else "gasolina"),
        "gearbox": raw["TRANSMISION"].map(clean).map({"MECANICA": "manual", "AUTOMATICA": "automatica"}),
        "body": raw["TIPO"].map(clean).map(CHILE),
        "awd": raw["TRACCION"].astype(str).str.contains("4x4"),
    })
    out.loc[out.engine.eq(0), "engine"] = None
    return finish(out, pd.to_numeric(raw["ANO"], errors="coerce").max())


def argentina(path, names: ModelNames) -> pd.DataFrame:
    """DNRPA, tabla de valuación (PDF). Needs `pdftotext` (poppler-utils)."""
    text = subprocess.run(["pdftotext", "-layout", str(path), "-"], check=True,
                          capture_output=True, text=True).stdout
    issued = int(re.search(r"Vigencia\s+\d\d/\d\d/(\d{4})", text).group(1))
    rows, columns, waiting = [], [], ""
    for line in text.replace("\f", "\n").splitlines():
        if "0Km" in line:
            columns = [(m.end(), m.group()) for m in re.finditer(r"0Km|\b20\d\d\b", line)]
            continue
        starts = re.match(r"\s*[IN]\s+\S+\s+(\S\s)?", line)
        prices = [(m.end(), int(m.group())) for m in re.finditer(r"(?<=\s)\d{6,10}(?=\s|$)", line)
                  if m.start() > 90]
        words = line[: re.search(r"\s\d{6,10}(?=\s|$)", line[90:]).start() + 90] if prices else line
        if starts:
            waiting = ""
            if not prices:
                waiting = line.strip()  # a long name: its prices come in the next line
                continue
        elif prices and waiting:
            words, waiting = f"{waiting}  {words.strip()}", ""
        if not prices or not columns:
            continue
        # Imported cars carry three code columns; those made there, four
        words = words.strip()
        codes = 3 if words[:1] == "I" else 4
        found = re.match(rf"[IN]\s+\S+\s+A(?:\s+\S+){{{codes}}}\s+(.+?)\s{{2,}}(.+)$", words)
        if found:
            brand, rest = brand_key(found.group(1)), clean(found.group(2))
            body = re.search(BODIES + "$", rest)
            if not body:
                continue  # trucks, buses and motorbikes
            for end, price in prices:
                label = min(columns, key=lambda c: abs(c[0] - end))[1]
                if label != "0Km":
                    rows.append((brand, rest[: body.start()].strip(), int(label), price, read_body(body.group())))
    out = pd.DataFrame(rows, columns=["brand", "text", "year", "price", "body"])
    return finish(describe(out, names), issued)


def brazil(prices, models, brands, names=None) -> pd.DataFrame:
    """Tabela FIPE (parquet, CC BY 4.0)."""
    price = pd.read_parquet(prices)
    price = price[(price.referencia == price.referencia.max()) & ~price.zero_km]
    model = pd.read_parquet(models)
    model = model[model.tipo_veiculo == "carro"].merge(
        pd.read_parquet(brands)[["codigo_marca", "marca"]].drop_duplicates("codigo_marca"), on="codigo_marca")
    rows = price.merge(model[["codigo_modelo", "marca", "modelo"]], on="codigo_modelo")
    out = pd.DataFrame({"brand": rows.marca.map(brand_key), "text": rows.modelo.map(clean),
                        "year": rows.ano_modelo, "price": rows.valor})
    out = describe(out, names)
    fuel = rows.combustivel.map({"Diesel": "diesel", "Elétrico": "electrico", "Híbrido": "hibrido"})
    out["fuel"] = fuel.fillna(out.fuel).values
    return finish(out, int(str(price.referencia.max())[:4]) + 1)


def peru(path, names: ModelNames) -> pd.DataFrame:
    """MEF, tabla de valores referenciales (Excel). Only the last three years."""
    raw = pd.read_excel(path, header=None, engine="calamine")
    head = raw.index[raw[0].astype(str).str.startswith("Categor")][0]
    years = [int(y) for y in raw.loc[head, [4, 5, 6]]] if pd.notna(raw.loc[head, 5]) else \
            [int(y) for y in raw.loc[head + 1, [4, 5, 6]]]
    raw = raw[raw[0].isin(["A1", "A2", "A3", "A4", "CAMIONETAS"]) & (raw[3].astype(str) != "OTROS MODELOS")]
    long = raw.melt(id_vars=[1, 3], value_vars=[4, 5, 6])
    out = pd.DataFrame({"brand": long[1].map(brand_key), "text": long[3].map(clean),
                        "year": long.variable.map(dict(zip([4, 5, 6], years))), "price": long.value})
    return finish(describe(out, names), max(years))


def describe(rows: pd.DataFrame, names: ModelNames) -> pd.DataFrame:
    """Turns one free description into model, version, engine, fuel and gearbox."""
    unique = rows[["brand", "text"]].drop_duplicates()
    parts = [names.split(b, t) for b, t in zip(unique.brand, unique.text)]
    unique = unique.assign(
        model=[p[0] for p in parts], version=[p[1] for p in parts],
        engine=unique.text.map(read_engine), fuel=unique.text.map(read_fuel).fillna("gasolina"),
        gearbox=unique.text.map(read_gearbox), awd=unique.text.map(read_awd))
    if "body" not in rows:
        unique["body"] = unique.text.map(read_body)
    return rows.merge(unique, on=["brand", "text"], how="left").drop(columns="text")


def ecuador(patiotuerca_2023, patiotuerca_2022, autocosmos_2022, names: ModelNames) -> pd.DataFrame:
    """Real adverts (Patiotuerca and Autocosmos), with kilometres. Prices in USD."""
    a = pd.read_csv(patiotuerca_2023, dtype=str)
    a = a[a["Categoría"].eq("USED")]
    first = pd.DataFrame({"brand": a["Marca"], "text": a["Modelo"], "year": a["Año"], "km": a["Kilómetraje"],
                          "price": a["Precio"], "listed": 2023,
                          "body": a["Subtipo"].map(clean).map(ECUADOR), "gear": a["Transmisión"], "fuel_text": a["Combustible"]})
    b = pd.read_csv(patiotuerca_2022, dtype=str)
    title = b["name"].fillna("").str.split().str.join(" ")
    second = pd.DataFrame({"brand": None, "text": title, "year": b["year"], "price": b["price"],
                           "km": b["km"].str.extract(r"([\d.]+) *Kms")[0].str.replace(".", ""), "listed": 2022})
    known = sorted({clean(x) for x in first.brand.dropna()}, key=len, reverse=True)
    second["brand"] = [next((k for k in known if clean(t).startswith(k + " ")), None) for t in second.text]
    second = second[second.brand.notna()]
    second["text"] = [clean(t)[len(k):] for t, k in zip(second.text, second.brand)]
    c = pd.read_csv(autocosmos_2022, dtype=str)
    third = pd.DataFrame({"brand": [n.split()[0] if isinstance(n, str) else None for n in c["name"]],
                          "text": c["model"].fillna("") + " " + c["version"].fillna(""), "year": c["year"],
                          "km": c["km"].str.extract(r"(\d+)")[0], "listed": 2022,
                          "price": c["price"].str.extract(r"([\d.]+)")[0]})
    rows = pd.concat([first, second, third], ignore_index=True).dropna(subset=["brand", "text", "price"])
    # "12.9" and "12.900" both mean 12,900
    parts = rows.price.str.strip().str.extract(r"^(\d+)(?:\.(\d{1,3}))?$")
    rows["price"] = pd.to_numeric(parts[0]) * 1000 + pd.to_numeric(parts[1].fillna("0").str.ljust(3, "0"))
    rows["km"] = pd.to_numeric(rows.km, errors="coerce")
    rows["year"] = pd.to_numeric(rows.year, errors="coerce")
    rows["brand"], rows["text"] = rows.brand.map(brand_key), rows.text.map(clean)
    rows = rows[rows.price.between(1500, 200000) & (rows.year <= rows.listed + 1) & (rows.year >= 1985)]
    rows["age"] = (rows.listed - rows.year).clip(lower=0)
    # A ten-year-old car with 180 km is a typing mistake
    rows.loc[(rows.km < 500 * rows.age.clip(lower=1)) | (rows.km > 600000), "km"] = None
    rows = rows.drop_duplicates(["brand", "text", "year", "km", "price"])
    out = describe(rows, names)
    out["fuel"] = out.fuel_text.map({"Diesel": "diesel", "Híbrido": "hibrido"}).fillna(out.fuel)
    out["gearbox"] = out.gear.map({"Manual": "manual", "Automática": "automatica"}).fillna(out.gearbox)
    out["year"] = out.year.astype(int)
    out["version"] = out.version.replace("", "ESTANDAR")
    out["model"] = one_spelling(out)
    # The same car, announced twice under two versions
    out = out[~out.duplicated(["brand", "model", "year", "km", "price"]) | out.km.isna()]
    return out[COLUMNS + ["km", "listed", "age"]].sort_values(["brand", "model", "year", "price"], ignore_index=True)
