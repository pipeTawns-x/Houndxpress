import axios, { isAxiosError } from "axios";
import type { AxiosRequestConfig, AxiosResponse } from "axios";
import { RepositoryError } from "./guideRepository.ts";
import { isStageCode } from "../domain/stages.ts";
import { notifySessionLost } from "./sessionEvents.ts";

/** Raíz de la API de Django. La web y la API comparten origen, así que no lleva dominio. */
export const API_URL = "/api/v1";
/** El asistente puede esperar 20 segundos al modelo; ninguna respuesta tarda más que esto. */
export const TIMEOUT_MS = 30_000;

export function readJson(response: AxiosResponse<unknown>): unknown {
  // Axios deja como texto lo que no pudo leer como JSON.
  if (typeof response.data === "string") {
    throw new RepositoryError("invalid_response", "La API no respondió con JSON válido.");
  }
  return response.data;
}
export function record(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}
export function apiFailure(response: Pick<AxiosResponse<unknown>, "status" | "data">): RepositoryError {
  const body = response.data;
  const code = record(body) ? body.code : undefined;
  const kind =
    response.status === 409
      ? code === "invalid_transition"
        ? "invalid_transition"
        : "duplicate"
      : response.status === 404
        ? "not_found"
        : response.status === 403
          ? "unauthorized"
          : response.status === 400 || response.status === 422
            ? "rejected"
            : "http";
  const current = record(body) && isStageCode(body.currentStatus) ? body.currentStatus : undefined;
  return new RepositoryError(
    kind,
    response.status === 403
      ? "Tu sesión no permite esta acción. Recarga la página o vuelve a iniciar sesión."
      : response.status === 409
        ? kind === "invalid_transition"
          ? "Conflicto (409): la etapa cambió. Actualiza la guía antes de volver a avanzar."
          : "Conflicto (409): ya existe una guía con ese número."
        : response.status === 404
          ? "No encontramos ese recurso. Revisa el número de guía."
          : response.status === 429
            ? "Has realizado muchas consultas. Espera un momento antes de reintentar."
            : response.status === 400 || response.status === 422
              ? "Revisa los datos del formulario e inténtalo de nuevo."
              : "No pudimos completar la operación. Inténtalo de nuevo más tarde.",
    response.status,
    current,
  );
}
/** Un 401 o 403 de una ruta privada, salvo el rechazo por CSRF, significa que ya no hay sesión. */
function isSessionLoss(url: string, response: AxiosResponse<unknown>) {
  if (url.startsWith("/auth/")) return false;
  if (response.status === 401) return true;
  if (response.status !== 403) return false;
  return !JSON.stringify(response.data ?? "").includes("CSRF");
}

/** La única instancia de Axios de cada cliente: dirección, tiempo límite, sesión y errores. */
export function createApiClient(fetchImpl: typeof fetch = (...args) => fetch(...args)) {
  const http = axios.create({
    baseURL: API_URL,
    // Una dirección completa se pega a la raíz en vez de salir hacia otro sitio.
    allowAbsoluteUrls: false,
    timeout: TIMEOUT_MS,
    headers: { Accept: "application/json" },
    adapter: "fetch",
    // Sin `Request`, el adaptador llama a fetch(url, opciones). La cookie solo va a este origen.
    env: {
      fetch: (url: string, init?: RequestInit) => fetchImpl(url, { ...init, credentials: "same-origin" }),
      Request: null,
    } as unknown as NonNullable<AxiosRequestConfig["env"]>,
  });
  http.interceptors.response.use(undefined, (error: unknown) => {
    if (!isAxiosError<unknown>(error) || !error.response) {
      throw new RepositoryError(
        "network",
        "Sin conexión con la API. Revisa tu conexión e inténtalo de nuevo.",
      );
    }
    if (isSessionLoss(error.config?.url ?? "", error.response)) notifySessionLost();
    throw apiFailure(error.response);
  });

  /** `url` es la ruta dentro de `API_URL`, por ejemplo `/guides/`. */
  function request(url: string, config: AxiosRequestConfig = {}) {
    return http.request<unknown>({ ...config, url });
  }
  async function write(url: string, method: "POST" | "PUT" | "DELETE", data?: unknown) {
    // Fetch a fresh body token before each write, including after login rotates CSRF.
    const token = readJson(await request("/auth/csrf/"));
    if (!record(token) || typeof token.csrfToken !== "string" || !token.csrfToken) {
      throw new RepositoryError(
        "invalid_response",
        "No se pudo obtener la protección de sesión. Inténtalo de nuevo.",
      );
    }
    return request(url, {
      method,
      data,
      headers: { "Content-Type": "application/json", "X-CSRFToken": token.csrfToken },
    });
  }
  return { request, write };
}
