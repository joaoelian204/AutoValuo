// Datos del formulario: textos, comprobaciones y conversión a lo que pide el API.
import type { CarDataSubmit } from "../services/api.service";
import type { CountryInfo } from "./catalog";

export interface CarForm {
  country: string;
  brand: string;
  model: string;
  year: string;
  version: string;
  kms: string;
  gearbox: string;
  fuel: string;
}

export type CarErrors = Partial<Record<keyof CarForm, string>>;

export const LABELS: Record<string, string> = {
  manual: "Manual",
  automatica: "Automática",
  gasolina: "Gasolina",
  diesel: "Diésel",
  hibrido: "Híbrido",
  electrico: "Eléctrico",
};

export const currentYear = new Date().getFullYear();

export const emptyCar = (country: string): CarForm => ({
  country,
  brand: "",
  model: "",
  year: "",
  version: "",
  kms: "",
  gearbox: "",
  fuel: "",
});

const always = (locale: string) =>
  new Intl.NumberFormat(locale, { maximumFractionDigits: 0, useGrouping: "always" } as unknown as Intl.NumberFormatOptions);
const numbers = always("es-EC");

export const formatNumber = (value: number): string => numbers.format(value);

const SIGNS: Record<string, string> = { BRL: "R$", PEN: "S/" };
export const CURRENCIES: Record<string, string> = {
  ARS: "pesos argentinos",
  BRL: "reales",
  CLP: "pesos chilenos",
  PEN: "soles",
  USD: "dólares",
};

export const formatPrice = (value: number, country: CountryInfo): string =>
  `${SIGNS[country.currency] ?? "$"}${always(country.locale).format(value)}`;

const MONTHS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];

/** "2026-12" -> "diciembre de 2026"; "2026" -> "2026". */
export function formatDate(date: string): string {
  const [year, month] = date.split("-");
  return month ? `${MONTHS[Number(month) - 1]} de ${year}` : year!;
}

export const onlyDigits = (text: string): string => text.replace(/\D/g, "");

export function checkCar(car: CarForm): CarErrors {
  const errors: CarErrors = {};
  if (!car.brand) errors.brand = "Elige la marca.";
  if (!car.model) errors.model = "Elige el modelo.";
  if (!car.year) errors.year = "Elige el año.";
  if (!car.kms || Number(car.kms) > 1_000_000) errors.kms = "Escribe los kilómetros, hasta 1.000.000.";
  return errors;
}

export const toSubmit = (car: CarForm): CarDataSubmit => ({
  country: car.country,
  brand: car.brand,
  model: car.model,
  year: Number(car.year),
  km: Number(car.kms),
  version: car.version || null,
  gearbox: car.gearbox || null,
  fuel: car.fuel || null,
});
