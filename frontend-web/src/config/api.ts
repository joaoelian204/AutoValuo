// Dirección del API. Vacía significa "este mismo sitio": en desarrollo la reenvía
// Vite y en Docker la reenvía nginx. En producción se define en .env.production.
export const API_BASE_URL: string = import.meta.env.VITE_API_BASE_URL ?? "";

// El servidor gratuito se duerme si nadie lo usa y tarda cerca de un minuto en despertar.
export const API_TIMEOUT = 100_000;
