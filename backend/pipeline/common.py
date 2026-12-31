"""Shared vocabulary: every country ends up with the same columns.

brand, model, version, year, price, engine, fuel, gearbox, awd  (+ km in listings)
"""

import re
import unicodedata

import pandas as pd

COLUMNS = ["brand", "model", "version", "year", "price", "engine", "fuel", "gearbox", "awd", "body"]
MIN_YEAR = 1995  # older cars are priced as classics, by their condition

BRAND_ALIASES = {
    "KIA MOTORS": "KIA", "GM - CHEVROLET": "CHEVROLET", "VW - VOLKSWAGEN": "VOLKSWAGEN",
    "VW": "VOLKSWAGEN", "MERCEDES": "MERCEDES BENZ", "MERCEDES-BENZ": "MERCEDES BENZ",
    "MERCEDES BENZ MERCEDES": "MERCEDES BENZ", "CITROËN": "CITROEN", "SSANG YONG": "SSANGYONG",
    "CAOA CHERY": "CHERY", "CAOA CHERY/CHERY": "CHERY", "GREAT WALL MOTORS": "GREAT WALL",
    "GWM": "GREAT WALL", "ROVER/LAND ROVER": "LAND ROVER", "LANDROVER": "LAND ROVER",
    "ALFA-ROMEO": "ALFA ROMEO", "MG MOTORS": "MG", "DS AUTOMOBILES": "DS", "RAM TRUCKS": "RAM",
    "JAC MOTORS": "JAC", "DFSK MOTORS": "DFSK", "BMW ALPINA": "BMW", "MINI COOPER": "MINI",
}
UPPER_BRANDS = {"BMW", "KIA", "BYD", "JAC", "GAC", "MG", "DS", "RAM", "GMC", "DFSK", "BAIC", "FAW",
                "DFM", "JMC", "SEAT", "FSO", "GWM", "ZX", "ZNA", "MAN", "UAZ", "TVR", "KYC", "SWM", "BAW"}


# Short names that are words, not initials
WORDS = {"GOL", "RIO", "KA", "UNO", "FOX", "BEN", "IDEA", "JOY", "FIT", "ACE", "ARGO", "ONE", "UP!", "FUN", "ION",
         "PRO", "MAX", "MINI", "SOL", "VAN", "CAB", "LUX", "TOP", "AIR", "NEW", "RAM", "ZOE", "LEO"}


def clean(text) -> str:
    text = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", text).strip().upper()


def brand_key(text) -> str:
    text = clean(text)
    return BRAND_ALIASES.get(text, text)


def pretty(text: str) -> str:
    """TOYOTA -> Toyota, but CX-5, BMW or RAV4 stay as they are."""
    def word(w):
        if w in WORDS:
            return w.capitalize()
        if any(c.isdigit() for c in w) or len(w) <= 3 or not re.search("[AEIOUY]", w):
            return w
        return "-".join(p.capitalize() if len(p) > 1 else p for p in w.split("-"))

    return " ".join(w if w in UPPER_BRANDS else word(w) for w in text.split())


def read_engine(text: str) -> float | None:
    found = re.search(r"(?<![\d.,])([0-8][.,]\d)(?!\d)", text)
    if found:
        value = float(found.group(1).replace(",", "."))
        return value if 0.6 <= value <= 8.5 else None
    found = re.search(r"(?<!\d)(\d{3,4}) ?CC", text)
    return round(int(found.group(1)) / 1000, 1) if found else None


def read_fuel(text: str) -> str | None:
    if re.search(r"\b(HYBRID|HIBRIDO|HEV|PHEV|MHEV|HV|E-?POWER|E-?TECH|RECHARGE)\b", text):
        return "hibrido"
    if re.search(r"\b(EV|BEV|ELECTRIC[OA]?|ELETRICO)\b", text):
        return "electrico"
    if re.search(r"\b(DIESEL|DIES|DIE|TDI|CDI|HDI|CRDI|DCI|JTD|TDCI|TD|TDSI|CDTI|DI-D|DID|D4D|D-4D|BLUEHDI|MULTIJET|DSL|PETROLERO)\b", text):
        return "diesel"
    return None


def read_gearbox(text: str) -> str | None:
    if re.search(r"\b(\d?A/?T\d?|T/A|AUT|AUTO|AUTOMATIC[OA]?|CVT|DSG|DCT|TIPTRONIC|S-?TRONIC|EASYTRONIC|EDC|EAT\d|X-?TRONIC|STEPTRONIC|DHT|\dAT|TIP|POWERSHIFT|EASYRTONIC)\b", text):
        return "automatica"
    if re.search(r"\b(\d?M/?T\d?|T/M|MEC|MAN|MANUAL|MECANIC[OA]|\dMT)\b", text):
        return "manual"
    return None


def read_awd(text: str) -> bool:
    return bool(re.search(r"\b(4 ?X ?4|4WD|AWD|4MATIC|QUATTRO|XDRIVE|4MOTION|ALL4|AWC)\b", text))


# Families that the sources with a model column miss or shorten
EXTRA_MODELS = [
    ("TOYOTA", "COROLLA CROSS"), ("TOYOTA", "YARIS CROSS"), ("TOYOTA", "FJ CRUISER"), ("TOYOTA", "GR86"),
    ("TOYOTA", "LAND CRUISER"), ("TOYOTA", "LAND CRUISER PRADO"), ("TOYOTA", "HILUX SW4"),
    ("SUZUKI", "GRAND VITARA"), ("SUZUKI", "GRAND NOMADE"), ("HYUNDAI", "SANTA FE"), ("HYUNDAI", "GRAND I10"),
    ("HYUNDAI", "ELANTRA"), ("JEEP", "GRAND CHEROKEE"), ("FORD", "BRONCO SPORT"), ("FORD", "ECOSPORT"),
    ("VOLKSWAGEN", "GOL TREND"), ("VOLKSWAGEN", "T-CROSS"), ("CHEVROLET", "GRAND BLAZER"),
    ("CHEVROLET", "GRAND VITARA"), ("CHEVROLET", "LUV D-MAX"), ("CHEVROLET", "D-MAX"), ("CHEVROLET", "VITARA"),
    ("CHEVROLET", "SPARK GT"), ("LAND ROVER", "RANGE ROVER"), ("LAND ROVER", "RANGE ROVER SPORT"),
    ("LAND ROVER", "RANGE ROVER EVOQUE"), ("LAND ROVER", "DISCOVERY SPORT"), ("CITROEN", "C4 CACTUS"),
    ("MITSUBISHI", "ECLIPSE CROSS"), ("MITSUBISHI", "MONTERO SPORT"), ("GREAT WALL", "WINGLE 5"),
]


class ModelNames:
    """Finds the model family at the start of a long description.

    'COROLLA CROSS XEI 2.0' -> 'COROLLA CROSS'. Names come from the sources that
    do publish the model in its own column.
    """

    def __init__(self, pairs):
        names: dict[str, set] = {}
        for brand, model in [*pairs, *EXTRA_MODELS]:
            if model and len(model.split()) <= 3:
                names.setdefault(brand, set()).add(model)
        self.names = {b: sorted(m, key=len, reverse=True) for b, m in names.items()}

    def split(self, brand: str, text: str) -> tuple[str, str]:
        text = re.sub(r"^(RAV|[A-Z]{1,2})[ -](\d{1,4})(?![\d.,])", r"\1\2", text)  # F 150, F-150 -> F150
        text = re.sub(rf"^(NEW|ALL NEW|NUEVO|NUEVA|NOVO|NOVA|{re.escape(brand)}) (?=\S)", "", text)
        for name in self.names.get(brand, ()):
            if text == name or text.startswith(name + " "):
                return name, text[len(name):].strip()
        first, _, rest = text.partition(" ")
        return first, rest


def one_spelling(rows: pd.DataFrame) -> pd.Series:
    """D-MAX, DMAX and D MAX are the same car: keep the most common spelling."""
    bare = rows.model.str.replace(r"[^A-Z0-9]", "", regex=True)
    common = rows.model.groupby([rows.brand, bare]).agg(lambda names: names.mode().iloc[0])
    return pd.Series([common.get((b, k), m) for b, k, m in zip(rows.brand, bare, rows.model)], index=rows.index)


def finish(rows: pd.DataFrame, max_year: int) -> pd.DataFrame:
    """Common clean-up: valid prices and years, one price per version and year."""
    rows = rows.copy()
    for column in COLUMNS:
        if column not in rows:
            rows[column] = None
    rows["price"] = pd.to_numeric(rows["price"], errors="coerce")
    rows["year"] = pd.to_numeric(rows["year"], errors="coerce")
    rows = rows[(rows.price > 0) & rows.year.between(MIN_YEAR, max_year)]
    rows = rows[rows.brand.astype(bool) & rows.model.astype(bool)]
    rows["year"] = rows.year.astype(int)
    rows["version"] = rows.version.fillna("").replace("", "ESTANDAR")
    rows["awd"] = [value is True or value == 1 for value in rows.awd]
    rows["engine"] = pd.to_numeric(rows.engine, errors="coerce").astype(float)
    rows["model"] = one_spelling(rows)
    group = ["brand", "model", "version", "year"]
    rows = rows.sort_values("price")
    groups = rows.groupby(group, sort=True)
    middle = groups[["engine", "fuel", "gearbox", "body"]].first()
    middle["price"] = groups["price"].median()
    middle["awd"] = groups["awd"].max()
    middle = middle.reset_index()
    return middle[COLUMNS]
