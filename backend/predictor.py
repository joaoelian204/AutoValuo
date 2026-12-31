"""Prices a car with the files the pipeline leaves in data/countries.

Plain Python on purpose: no pandas or scikit-learn at run time, so the free
server wakes up sooner and a library update cannot break the model.
"""

import gzip
import json
import math
from datetime import date
from pathlib import Path
from statistics import median

DATA = Path(__file__).parent / "data" / "countries"
KM_PER_YEAR = 12000
FEW_ADVERTS = 20
OLDEST = 30  # adverts of older cars no longer get cheaper
NAN = float("nan")


class CarNotFound(ValueError):
    """The brand, model, version or year is not in that country's data."""


class Country:
    def __init__(self, path: Path):
        with gzip.open(path, "rt", encoding="utf-8") as file:
            data = json.load(file)
        self.info: dict = data["info"]
        self.cars: dict = data["cars"]
        self.model: dict = data["model"]
        self.km: dict = data["km"]
        self.errors: dict = data["errors"]
        self.twins: dict = data.get("twins", {})  # Suzuki Forsa: learnt as Chevrolet
        self.curve: list = data["curves"]["all"]

    # --- the trained model -------------------------------------------------

    def _learned(self, key: str, brand: str, version: str | None, car: dict, age: float) -> float:
        """Log price according to the trained model."""
        m = self.model
        name = key.split("|", 1)[1]
        brand = self.twins.get(key, brand)
        key = f"{brand}|{name}"
        if self.info["kind"] == "adverts":
            age = min(age, OLDEST)
        brand, key = brand.upper(), key.upper()  # shown as "Toyota", learned as "TOYOTA"
        engine = car["engine"]
        diesel, automatic = car["fuel"] == "diesel", car["gearbox"] == "automatica"
        line = [1, age, age * age, math.log(max(engine or 2, 0.6)), diesel, automatic, bool(car["awd"])]
        brand_effect, model_effect = m["brands"].get(brand, 0.0), m["models"].get(key)
        value = sum(a * b for a, b in zip(m["line"], line)) + brand_effect + (model_effect or 0.0) + m["start"]
        inputs = [age, engine or NAN, diesel, car["fuel"] == "hibrido", car["fuel"] == "electrico", automatic,
                  car["gearbox"] == "manual", bool(car["awd"]), brand_effect,
                  NAN if model_effect is None else model_effect]
        for tree in m["trees"]:
            node = tree[0]
            while len(node) > 1:
                x = inputs[node[0]]
                left = node[4] if x != x else x <= node[1]
                node = tree[node[2] if left else node[3]]
            value += node[0]
        if version:
            value += m["versions"].get(f"{key}|{version.upper()}", 0.0)
        return value

    # --- finding the car ---------------------------------------------------

    def find(self, brand: str, model: str) -> list:
        try:
            return self.cars[brand][model]
        except KeyError:
            raise CarNotFound("No tenemos esa marca y modelo en este país.") from None

    def years(self, rows: list, this_year: int) -> tuple[int, int]:
        first, last = min(r["y"][0] for r in rows), max(r["y"][1] for r in rows)
        if self.info["kind"] == "adverts" and last >= self.info["year"] - 1:
            last = this_year  # still on sale then: read by age, newer ones fit too
        return first, last

    def base_price(self, brand, model, version, year, choices) -> dict:
        """Price before looking at the kilometres, and where it comes from."""
        rows = self.find(brand, model)
        key = f"{brand}|{model}"
        age = self.info["year"] - year
        chosen = next((r for r in rows if r["v"] == version), None) if version else None
        if version and chosen is None:
            raise CarNotFound("No tenemos esa versión de este modelo.")

        if chosen and self.info["kind"] == "table":
            price = price_in(chosen, year)
            if price:
                return {"price": price, "source": "table", "matches": 1}

        # Version unknown, or without a price for that year: the model and its sisters
        if self.info["kind"] == "adverts" and not chosen:
            chosen = next(r for r in rows if r["v"] == "")  # every advert of the model
        same = [r for r in rows if all(v is None or r[k] == v for k, v in choices.items())]
        pool = [chosen] if chosen else ([r for r in same if price_in(r, year)] or same or rows)
        guesses = []
        for row in pool:
            car = {k: choices.get(k) if choices.get(k) is not None else row[k]
                   for k in ("engine", "fuel", "gearbox", "awd")}
            guesses.append(self._learned(key, brand, version, car, age))
        value = median(guesses)
        if self.info["kind"] == "table":
            seen = [math.log(p) for r in ([] if chosen else pool) if (p := price_in(r, year))]
            if seen:
                value = (value + median(seen)) / 2
            return {"price": math.exp(value), "source": "model", "matches": len(seen)}
        return {"price": math.exp(value), "source": "adverts",
                "matches": chosen["n"]}

    def odd_km(self, age: int, km: float) -> bool:
        """Old odometers have five digits and start again at 100,000: 20,000 km on a
        car from 1998 says nothing, so it is priced as one with the usual kilometres."""
        return age >= 15 and km < self.km["usual"][min(age, 30)] * 0.25

    def _error(self, base: dict, age: int, adverts: int) -> dict:
        groups = self.errors.get("groups")
        if not groups:
            return self.errors["known" if base["source"] == "table" else "guessed"]
        return [g for g in groups if g["from"] <= age and g["few"] == (adverts < FEW_ADVERTS)][-1]

    def km_factor(self, age: int, km: float) -> float:
        usual = self.km["usual"][min(max(age, 0), 30)]
        extra = min(max((km - usual) / 1e5, -1.5), 2.0)
        return math.exp(self.km["slope"] * extra)

    # --- the answer --------------------------------------------------------

    def predict(self, car: dict, today: date | None = None) -> dict:
        this_year = (today or date.today()).year
        brand, model, version, year = car["brand"], car["model"], car.get("version"), car["year"]
        choices = {k: car.get(k) for k in ("engine", "fuel", "gearbox", "awd")}
        rows = self.find(brand, model)
        first, last = self.years(rows, this_year)
        if not first <= year <= last:
            raise CarNotFound(f"De ese modelo tenemos datos de {first} a {last}.")
        # Tables are read by model year. Adverts are read by age: a car that is
        # seven years old today is compared with one that was seven years old then.
        listed = self.info["year"] - this_year if self.info["kind"] == "adverts" else 0
        base = self.base_price(brand, model, version, year + listed, choices)
        age = max(this_year - year, 0)
        km = self.km["usual"][min(age, 30)] if self.odd_km(age, car["km"]) else car["km"]
        factor = self.km_factor(age, km)
        price = base["price"] * factor

        adverts = next((r["n"] for r in rows if r["v"] == "" and "n" in r), 0)
        error = self._error(base, age, adverts)
        return {
            "estimatedPrice": round_price(price),
            "priceRange": {"min": round_price(price * math.exp(error["low"])),
                           "max": round_price(price * math.exp(error["high"]))},
            "typicalError": round(error["typical"] * 100, 1),
            "basis": {"source": base["source"], "matches": base["matches"]},
            "steps": self._steps(brand, model, version, year, listed, choices, base["price"], factor, this_year),
            "projection": self._projection(brand, model, version, year, listed, choices, age, km, price),
            "usualKm": self.km["usual"][min(age, 30)],
            "warnings": self._warnings(age, car["km"], adverts),
        }

    def _steps(self, brand, model, version, year, listed, choices, base, factor, this_year) -> dict:
        """From the newest one of its kind to this car: years first, then kilometres."""
        rows = [r for r in self.find(brand, model) if not version or r["v"] == version]
        newest = self.years(rows, this_year)[1]
        start = self.base_price(brand, model, version, newest + listed, choices)["price"] if newest > year else base
        return {"newestYear": newest, "newestPrice": round_price(start),
                "years": round((base / start - 1) * 100, 1), "km": round((factor - 1) * 100, 1)}

    def _projection(self, brand, model, version, year, listed, choices, age, km, price) -> list:
        """The same car as it gets older, at today's prices.

        Half of each step is what the model learnt for this car and half the
        country's usual fall, because a car launched recently has no old examples.
        """
        if self.info.get("fiscal"):
            return []  # that table falls 10 % a year by law, not by market
        rows = self.find(brand, model)
        row = next((r for r in rows if r["v"] == version), None) or rows[0]
        car = {k: choices.get(k) if choices.get(k) is not None else row[k]
               for k in ("engine", "fuel", "gearbox", "awd")}
        key, now = f"{brand}|{model}", self.info["year"] - year - listed
        start = self._learned(key, brand, version, car, now)
        points, last = [], price
        for ahead in range(6):
            own = math.exp(self._learned(key, brand, version, car, now + ahead) - start)
            later = math.sqrt(min(own, 1) * self._usual_fall(now, ahead))
            wear = self.km_factor(age + ahead, km + KM_PER_YEAR * ahead) / self.km_factor(age, km)
            last = min(last, price * later * wear)
            points.append({"years": ahead, "price": round_price(last)})
        return points

    def _usual_fall(self, age: int, ahead: int) -> float:
        last = len(self.curve) - 1
        yearly = self.curve[last] / self.curve[last - 1]
        kept = lambda a: self.curve[a] if a <= last else self.curve[last] * yearly ** (a - last)
        return kept(max(age, 0) + ahead) / kept(max(age, 0))

    def _warnings(self, age: int, km: float, adverts: int) -> list[str]:
        notes = []
        usual = self.km["usual"][min(age, 30)]
        if self.info["kind"] == "adverts":
            notes.append("Es lo que piden los vendedores en anuncios de usados de "
                         f"{self.info['year'] - 1} y {self.info['year']}, comparando autos de la misma edad. "
                         "Al negociar suele bajar.")
            if adverts < FEW_ADVERTS:
                notes.append(f"Solo hay {adverts} anuncios de este modelo: el precio es menos seguro.")
        if self.info.get("fiscal"):
            notes.append("Este país solo publica un valor para impuestos, que puede alejarse del precio de la calle.")
        if km > max(usual * 2.2, 60000):
            notes.append("Tiene muchos más kilómetros de lo normal para su edad: tómalo con cautela.")
        elif self.odd_km(age, km):
            notes.append("Con tan pocos kilómetros para su edad, lo normal es que el marcador haya dado la vuelta. "
                         f"Calculamos con lo habitual, unos {usual // 1000}.000 km.")
        elif age >= 4 and km < usual * 0.25:
            notes.append("Tiene muy pocos kilómetros para su edad. Revisa que el número esté completo.")
        return notes


def price_in(row: dict, year: int) -> float | None:
    index = year - row["y"][0]
    prices = row.get("p") or []
    return prices[index] if 0 <= index < len(prices) else None


def round_price(value: float) -> int:
    """Three figures: more would pretend an accuracy it does not have."""
    if value <= 0:
        return 0
    step = 10 ** max(int(math.floor(math.log10(value))) - 2, 0)
    return int(round(value / step) * step)


def load_countries(folder: Path = DATA) -> dict[str, Country]:
    return {path.name.split(".")[0]: Country(path) for path in sorted(folder.glob("*.json.gz"))}
