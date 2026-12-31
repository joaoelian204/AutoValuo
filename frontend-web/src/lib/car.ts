// Datos del formulario: opciones, comprobaciones y conversión a lo que pide el API.
import type { CarDataSubmit } from "../services/api.service";

export interface CarForm {
  year: string;
  price: string;
  kms: string;
  fuel: string;
  transmission: string;
  seller: string;
  owners: string;
}

export type CarErrors = Partial<Record<keyof CarForm, string>>;

export const CHOICES = [
  {
    field: "fuel",
    label: "Combustible",
    options: [
      { value: "Petrol", label: "Gasolina" },
      { value: "Diesel", label: "Diésel" },
      { value: "CNG", label: "Gas" },
    ],
  },
  {
    field: "transmission",
    label: "Transmisión",
    options: [
      { value: "Manual", label: "Manual" },
      { value: "Automatic", label: "Automática" },
    ],
  },
  {
    field: "seller",
    label: "Quién lo vende",
    options: [
      { value: "Dealer", label: "Concesionario" },
      { value: "Individual", label: "Particular" },
    ],
  },
  {
    field: "owners",
    label: "Dueños anteriores",
    options: [
      { value: "0", label: "Ninguno" },
      { value: "1", label: "1" },
      { value: "2", label: "2" },
      { value: "3", label: "3 o más" },
    ],
  },
] as const;

export const MIN_YEAR = 1990;
export const currentYear = new Date().getFullYear();

export const emptyCar = (): CarForm => ({
  year: "",
  price: "",
  kms: "",
  fuel: "",
  transmission: "",
  seller: "",
  owners: "",
});

const numbers = new Intl.NumberFormat("es-EC", {
  maximumFractionDigits: 0,
  useGrouping: "always",
} as unknown as Intl.NumberFormatOptions);

export const formatNumber = (value: number): string => numbers.format(value);

/** Los precios del API vienen en miles. */
export const formatPrice = (thousands: number): string =>
  `$${formatNumber(thousands * 1000)}`;

export const onlyDigits = (text: string): string => text.replace(/\D/g, "");

export function checkCar(car: CarForm): CarErrors {
  const errors: CarErrors = {};
  const year = Number(car.year);
  const price = Number(car.price);

  if (!car.year || year < MIN_YEAR || year > currentYear) {
    errors.year = `Escribe un año entre ${MIN_YEAR} y ${currentYear}.`;
  }
  if (!car.price || price < 1000 || price > 500_000) {
    errors.price = "Escribe un precio entre $1.000 y $500.000.";
  }
  if (!car.kms || Number(car.kms) > 1_000_000) {
    errors.kms = "Escribe los kilómetros, hasta 1.000.000.";
  }
  for (const { field } of CHOICES) {
    if (!car[field]) errors[field] = "Elige una opción.";
  }
  return errors;
}

export const toSubmit = (car: CarForm): CarDataSubmit => ({
  Year: Number(car.year),
  Present_Price: Number(car.price) / 1000,
  Kms_Driven: Number(car.kms),
  Fuel_Type: car.fuel,
  Seller_Type: car.seller,
  Transmission: car.transmission,
  Owner: Number(car.owners),
});
