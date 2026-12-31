// Comunicación con el API de valoración.
import { API_BASE_URL, API_TIMEOUT } from "../config/api";

export interface CarDataSubmit {
  country: string;
  brand: string;
  model: string;
  year: number;
  km: number;
  version: string | null;
  gearbox: string | null;
  fuel: string | null;
}

export interface ValuationResult {
  estimatedPrice: number; // en la moneda del país
  priceRange: { min: number; max: number };
  typicalError: number;
  /** De dónde sale: tabla oficial, modelo entrenado o anuncios. */
  basis: { source: "table" | "model" | "adverts"; matches: number };
  steps: { newestYear: number; newestPrice: number; years: number; km: number };
  projection: { years: number; price: number }[];
  usualKm: number;
  vehicleAge: number;
  warnings: string[];
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      signal: AbortSignal.timeout(API_TIMEOUT),
    });
  } catch (error) {
    const timedOut = error instanceof DOMException && error.name === "TimeoutError";
    throw new Error(
      timedOut
        ? "El servidor tardó demasiado en responder. Vuelve a intentarlo."
        : "No hay conexión con el servidor. Revisa tu internet y vuelve a intentarlo.",
    );
  }

  const body = await response.json().catch(() => null);
  if (!response.ok || body === null) {
    throw new Error(body?.error ?? "El servidor no pudo responder. Vuelve a intentarlo en un momento.");
  }
  return body as T;
}

/** Despierta el servidor mientras se llena la hoja. Si falla, ya avisará el cálculo. */
export function wakeServer(): void {
  request("/api/health").catch(() => undefined);
}

export function predictPrice(car: CarDataSubmit): Promise<ValuationResult> {
  return request<ValuationResult>("/api/predict", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(car),
  });
}
