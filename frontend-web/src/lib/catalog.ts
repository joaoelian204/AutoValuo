import { BODIES, type Body } from "./bodies";

// Países, marcas y modelos. Son archivos del propio sitio: las listas se llenan
// al momento, aunque el servidor que calcula el precio esté dormido.

export interface CountryInfo {
  code: string;
  name: string;
  currency: string;
  locale: string;
  kind: "table" | "adverts";
  fiscal?: boolean;
  sourceName: string;
  url: string;
  date: string;
  year: number;
  rows: number;
  brands: number;
  models: number;
  errors: { known: { typical: number }; guessed: { typical: number }; versions?: { typical: number }; groups?: { from: number; few: boolean; typical: number }[] };
  curves: { all: number[]; brands: Record<string, number[]> };
}

type Row = [
  name: string,
  first: number,
  last: number,
  engine: number | null,
  fuel: string | null,
  gearbox: string | null,
  awd: 0 | 1,
  body: Body | null,
];
export type Catalog = Record<string, Record<string, Row[]>>;

const saved = new Map<string, Promise<unknown>>();

function load<T>(file: string): Promise<T> {
  let request = saved.get(file) as Promise<T> | undefined;
  if (!request) {
    request = fetch(`/data/${file}.json`).then((answer) => {
      if (!answer.ok) throw new Error(String(answer.status));
      return answer.json() as Promise<T>;
    });
    saved.set(file, request);
    request.catch(() => saved.delete(file)); // así se puede volver a intentar
  }
  return request;
}

export const loadCountries = () => load<CountryInfo[]>("countries");
export const loadCatalog = (code: string) => load<Catalog>(code);

const ZONES: Record<string, string> = {
  "America/Guayaquil": "ecuador",
  "Pacific/Galapagos": "ecuador",
  "America/Santiago": "chile",
  "America/Punta_Arenas": "chile",
  "America/Lima": "peru",
  "America/Sao_Paulo": "brazil",
  "America/Fortaleza": "brazil",
  "America/Manaus": "brazil",
  "America/Bahia": "brazil",
  "America/Recife": "brazil",
};

/** Un punto de partida según el reloj del equipo; se puede cambiar. */
export function likelyCountry(): string {
  const zone = Intl.DateTimeFormat().resolvedOptions().timeZone ?? "";
  if (/Argentina|Buenos_Aires/.test(zone)) return "argentina";
  return ZONES[zone] ?? "ecuador";
}

/** Marcas más buscadas primero y luego todas por orden alfabético. */
const COMMON = ["Toyota", "Chevrolet", "KIA", "Hyundai", "Nissan", "Ford", "Volkswagen", "Suzuki", "Mazda", "Renault"];

export function brandGroups(catalog: Catalog) {
  const all = Object.keys(catalog).sort((a, b) => a.localeCompare(b, "es"));
  return { common: COMMON.filter((brand) => brand in catalog), all };
}

export const modelsOf = (catalog: Catalog, brand: string) =>
  Object.keys(catalog[brand] ?? {}).sort((a, b) => a.localeCompare(b, "es", { numeric: true }));

export function yearsOf(rows: Row[], country: CountryInfo): number[] {
  if (!rows.length) return [];
  const first = Math.min(...rows.map((row) => row[1]));
  let last = Math.max(...rows.map((row) => row[2]));
  // Los anuncios se leen por edad: si se seguía vendiendo, sirven los años posteriores.
  if (country.kind === "adverts" && last >= country.year - 1) last = new Date().getFullYear();
  return Array.from({ length: last - first + 1 }, (_, i) => last - i);
}

const GEARBOX: Record<string, string> = { manual: "manual", automatica: "automática" };
const FUEL: Record<string, string> = { diesel: "diésel", hibrido: "híbrido", electrico: "eléctrico" };

/** Versiones de ese año, con los datos que ayudan a reconocerlas. */
export function versionsOf(rows: Row[], year: number, country: CountryInfo, model: string) {
  return rows
    .filter((row) => row[0] && (country.kind === "adverts" || (row[1] <= year && year <= row[2])))
    .map(([name, , , engine, fuel, gearbox, awd]) => {
      const known = name.toLowerCase();
      const extras = [
        engine && !known.includes(engine.toFixed(1)) ? engine.toFixed(1) : "",
        gearbox ? GEARBOX[gearbox] : "",
        fuel ? FUEL[fuel] : "",
        awd && !/4x4|4wd|awd/.test(known) ? "4x4" : "",
      ].filter(Boolean);
      // "2" solo no dice nada: se lee "Forsa 2".
      const full = name.length < 3 ? `${model} ${name}` : name;
      return { name, label: extras.length ? `${full} (${extras.join(", ")})` : full };
    })
    .sort((a, b) => a.name.localeCompare(b.name, "es", { numeric: true }));
}

/** Solo se pregunta lo que de verdad cambia entre las versiones de ese año. */
export function optionsOf(rows: Row[], year: number, column: 4 | 5): string[] {
  const here = rows.filter((row) => row[1] <= year && year <= row[2]);
  return [...new Set((here.length ? here : rows).map((row) => row[column]).filter((v): v is string => !!v))].sort();
}

/** Tipo de auto: el de la versión elegida o el más habitual del modelo ese año. */
export function bodyOf(rows: Row[], year: number, version: string): Body | null {
  const here = rows.filter((row) => !year || (row[1] <= year && year <= row[2]));
  const chosen = here.find((row) => version && row[0] === version)?.[7];
  if (chosen) return chosen;
  const found = (here.length ? here : rows).map((row) => row[7]).filter((body): body is Body => BODIES.includes(body!));
  const count = (body: Body) => found.filter((other) => other === body).length;
  return [...new Set(found)].sort((a, b) => count(b) - count(a))[0] ?? null;
}
