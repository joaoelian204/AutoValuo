"""Finds and downloads the newest file of each source."""

import re
from datetime import date
from html import unescape
from pathlib import Path
from urllib.parse import urljoin

import requests

BROWSER = {"User-Agent": "Mozilla/5.0 (compatible; price-table-updater)"}
MAX_BYTES = 60_000_000

CHILE = "https://www.sii.cl/servicios_online/1049-2612.html"
ARGENTINA = "https://www.dnrpa.gov.ar/portal_dnrpa/valuaciones2.php"
PERU = "https://www.gob.pe/institucion/mef/normas-legales/7623157-008-2026-ef-15"
PERU_SEARCH = "https://www.gob.pe/institucion/mef/normas-legales"
BRAZIL = "https://www.kaggle.com/api/v1/datasets/download/caiquedourado/fipe-ficha-tecnica-veiculos/"


def page(url: str, **params) -> str:
    answer = requests.get(url, headers=BROWSER, params=params or None, timeout=60)
    answer.raise_for_status()
    return answer.text


def download(url: str, target: Path) -> Path:
    with requests.get(url, headers=BROWSER, timeout=120, stream=True) as answer:
        answer.raise_for_status()
        size = 0
        with open(target, "wb") as file:
            for block in answer.iter_content(1 << 16):
                size += len(block)
                if size > MAX_BYTES:
                    raise ValueError(f"{url} es demasiado grande")
                file.write(block)
    return target


def expect(path: Path, start: bytes) -> Path:
    """A site that changed usually answers with a web page instead of the file."""
    with open(path, "rb") as file:
        if not file.read(len(start)) == start:
            raise ValueError(f"{path.name} no es el tipo de archivo esperado")
    return path


def chile(folder: Path) -> dict:
    links = re.findall(r'href="([^"]*liv(20\d\d)\.xlsx)"', page(CHILE))
    link, year = max(links, key=lambda found: found[1])
    file = expect(download(urljoin(CHILE, link), folder / "chile.xlsx"), b"PK")
    return {"file": file, "date": year, "url": CHILE}


def argentina(folder: Path) -> dict:
    links = re.findall(r'href\s*=\s*"([^"]*valuacion/informacion/(\d\d)-(\d\d)-(20\d\d)\.pdf)"', page(ARGENTINA))
    link, _, month, year = max(links, key=lambda found: (found[3], found[2], found[1]))
    file = expect(download(urljoin(ARGENTINA, link), folder / "argentina.pdf"), b"%PDF")
    return {"file": file, "date": f"{year}-{month}", "url": ARGENTINA}


def peru(folder: Path) -> dict:
    """The resolution changes address every year: look for the newest one first."""
    address = PERU
    for year in (date.today().year + 1, date.today().year):
        found = re.findall(rf'href="(/institucion/mef/normas-legales/\d+-0*\d+-{year}-ef-15)"',
                           page(PERU_SEARCH, **{"filter[terms]": "tabla de valores referenciales de vehículos"}))
        ready = [u for u in dict.fromkeys(found) if "anexo-tvr" in page(urljoin(PERU, u)).lower()]
        if ready:
            address = urljoin(PERU, ready[0])
            break
    files = [unescape(u) for u in re.findall(r'https://cdn[^"]+\.xlsx[^"]*', page(address))]
    link = next(u for u in files if "continuacion" not in u.lower())
    year = re.search(r"-(20\d\d)\.xlsx", link).group(1)
    return {"file": expect(download(link, folder / "peru.xlsx"), b"PK"), "date": year, "url": address}


def brazil(folder: Path) -> dict:
    files = {name: expect(download(f"{BRAZIL}{name}.parquet", folder / f"{name}.parquet"), b"PAR1")
             for name in ("precos", "modelos", "marcas")}
    return {"file": files, "url": "https://www.kaggle.com/datasets/caiquedourado/fipe-ficha-tecnica-veiculos"}
