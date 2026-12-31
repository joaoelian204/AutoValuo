"""Body of each car (saloon, SUV, pick-up...), so that the page can draw it.

Chile gives it for every version. The other tables say it badly or not at all, so
they use what was learnt from Chile for that model. It does not touch the price.
"""

import json
import re
from pathlib import Path

import pandas as pd

KNOWN = Path(__file__).parent / "model_bodies.json"
CHILE = {"SEDAN": "sedan", "HATCHBACK": "hatchback", "SUV": "suv", "CAMIONETA": "pickup", "VAN": "van",
         "COUPE": "coupe", "CABRIOLET": "cabrio"}
ECUADOR = {"TODOTERRENO": "suv", "TODOTERRENO LIGERO": "suv", "CROSSOVER": "suv", "SUV": "suv", "SEDAN": "sedan",
           "CAMIONETA DOBLE CABINA": "pickup", "CAMIONETA CABINA SIMPLE": "pickup", "CAMIONETA CABINA Y MEDIA": "pickup",
           "HATCHBACK (5 PUERTAS)": "hatchback", "HATCHBACK (3 PUERTAS)": "hatchback", "COUPE": "coupe",
           "CONVERTIBLE": "cabrio", "VAN": "van", "MINI VAN (MPV)": "van", "VAN PASAJEROS": "van",
           "VAN DE CARGA": "van", "STATION WAGON": "suv"}
# The tables take these open two-seaters for saloons
OPEN = {("BMW", "Z3"), ("BMW", "Z4"), ("MAZDA", "MX-5"), ("MAZDA", "MX5"), ("PORSCHE", "BOXSTER")}
WORDS = [
    ("cabrio", r"CABRIO|CONVERTIBLE|DESCAPOTABLE|ROADSTER|SPIDER|SPYDER"),
    ("pickup", r"PICK ?-?UP|DOBLE CABINA|CABINA (DOBLE|SIMPLE)|CD 4X[24]|\b(D/C|C/D|S/C|CAB\. ?DUPLA|CAB\. ?SIMPLES)"),
    ("van", r"FURGON|\bVAN\b|MINIBUS|MINIVAN"),
    ("coupe", r"\bCOUPE\b|SEDAN 2 PUERTAS"),
    ("hatchback", r"SEDAN [35] PUERTAS|HATCH"),
    ("sedan", r"SEDAN"),
    ("suv", r"\bSUV\b|TODO TERRENO|RURAL|\bWAGON\b|FAMILIAR"),
]


def read_body(text: str) -> str | None:
    return next((body for body, words in WORDS if re.search(words, text)), None)


def load() -> dict:
    return json.loads(KNOWN.read_text()) if KNOWN.exists() else {}


def learn(rows: pd.DataFrame, sure: bool = False) -> None:
    """Keeps the most common body of each model. What Chile says (`sure`) wins."""
    known = load()
    rows = rows[rows.body.notna()]
    for (brand, model), body in rows.groupby(["brand", "model"]).body.agg(lambda b: b.mode().iloc[0]).items():
        models = known.setdefault(brand, {})
        if sure or model not in models:
            models[model] = body
    KNOWN.write_text(json.dumps({b: dict(sorted(m.items())) for b, m in sorted(known.items())}, indent=0) + "\n")


class Finder:
    """The same model under another brand (Grand Vitara), or a longer name of one that is known."""

    def __init__(self):
        self.known = load()
        self.anywhere: dict = {}
        for models in self.known.values():
            for model, body in models.items():
                self.anywhere.setdefault(model, body)

    def __call__(self, brand: str, model: str) -> str | None:
        if (brand, model) in OPEN:
            return "cabrio"
        models = self.known.get(brand, {})
        found = models.get(model) or (self.anywhere.get(model) if len(model) > 3 else None)
        if not found and brand in ("BMW", "MERCEDES BENZ") and re.match(r"[A-Z]{0,2} ?\d{3}", model):
            return "sedan"
        words = model.split()
        while not found and len(words) > 1:
            words.pop()
            found = models.get(" ".join(words))
        if not found:  # Z4 here, Z4 2.5I there
            longer = [body for name, body in models.items() if name.startswith(model + " ")]
            found = max(sorted(set(longer)), key=longer.count) if longer else None
        return found


def fill(rows: pd.DataFrame, sure: bool = False) -> pd.Series:
    """`sure`: the table itself says the body. Otherwise the learnt one goes first."""
    find = Finder()
    pairs = rows[["brand", "model"]].drop_duplicates()
    answers = {(b, m): find(b, m) for b, m in zip(pairs.brand, pairs.model)}
    learnt = pd.Series([answers[k] for k in zip(rows.brand, rows.model)], index=rows.index, dtype=object)
    own = rows.body.astype(object).where(rows.body.notna(), None)
    first, second = (own, learnt) if sure else (learnt, own)
    return first.where(first.notna(), second)
