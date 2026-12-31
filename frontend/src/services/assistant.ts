import { createApiClient, readJson, record } from "./apiClient.ts";
import { RepositoryError } from "./guideRepository.ts";
import { isStageCode } from "../domain/stages.ts";
import type { StageCode } from "../domain/index.ts";

export interface OrderCardData {
  trackingNumber: string;
  description: string;
  destination: string;
  currentStatus: StageCode;
  lastLocation: string;
  lastMovementAt: string;
  daysWithoutMovement: number;
  stalled: boolean;
  /** Cuándo se leyó la página pública de estado; `null` si no hay lectura. */
  readAt: string | null;
}

export interface BorderWait {
  port: string;
  crossing: string;
  lane: "standard" | "fast";
  minutes: number;
  readAt: string;
  source: "CBP";
}

export interface Turn {
  role: "customer" | "assistant";
  text: string;
  guides: OrderCardData[];
  borderWait?: BorderWait | null;
  notice?: string;
  /** El mensaje enviado tal como lo guardó el servidor, con los datos sensibles cubiertos. */
  echo?: string;
}

const URL = "/api/v1/assistant/messages/";

const invalid = () => new RepositoryError("invalid_response", "No pudimos leer la respuesta del asistente.");
const text = (value: unknown) => (typeof value === "string" ? value : "");

export function parseCard(value: unknown): OrderCardData {
  if (!record(value) || typeof value.trackingNumber !== "string" || !isStageCode(value.currentStatus)) {
    throw invalid();
  }
  return {
    trackingNumber: value.trackingNumber,
    description: text(value.description),
    destination: text(value.destination),
    currentStatus: value.currentStatus,
    lastLocation: text(value.lastLocation),
    lastMovementAt: text(value.lastMovementAt),
    daysWithoutMovement: Number(value.daysWithoutMovement) || 0,
    stalled: value.stalled === true,
    readAt: typeof value.readAt === "string" ? value.readAt : null,
  };
}

const cards = (value: unknown) => (Array.isArray(value) ? value.map(parseCard) : []);

function parseBorderWait(value: unknown): BorderWait | null {
  if (!record(value) || typeof value.minutes !== "number") return null;
  return {
    port: text(value.port),
    crossing: text(value.crossing),
    lane: value.lane === "fast" ? "fast" : "standard",
    minutes: value.minutes,
    readAt: text(value.readAt),
    source: "CBP",
  };
}

/** El mensaje común del 404 habla de números de guía, que aquí no aplica. */
function explain(error: unknown): never {
  if (error instanceof RepositoryError && error.status === 404) {
    throw new RepositoryError("network", "El asistente no está disponible en este momento.", 404);
  }
  if (error instanceof RepositoryError && error.status === 429) {
    throw new RepositoryError(
      "http",
      "Llegaste al límite de 20 mensajes por minuto. Espera un momento y reintenta.",
      429,
    );
  }
  throw error;
}

export function createAssistantClient(fetchImpl?: typeof fetch) {
  const api = createApiClient(fetchImpl);
  return {
    async history(): Promise<Turn[]> {
      const body = await api.request(URL).then(readJson).catch(explain);
      if (!record(body) || !Array.isArray(body.messages)) throw invalid();
      return body.messages.filter(record).map((item) => ({
        role: item.role === "customer" ? "customer" : "assistant",
        text: text(item.text),
        guides: cards(item.guides),
      }));
    },
    async send(message: string): Promise<Turn> {
      const body = await api.write(URL, "POST", { message }).then(readJson).catch(explain);
      if (!record(body) || typeof body.reply !== "string") throw invalid();
      return {
        role: "assistant",
        text: body.reply,
        guides: cards(body.guides),
        borderWait: parseBorderWait(body.borderWait),
        notice: text(body.notice),
        ...(typeof body.message === "string" ? { echo: body.message } : {}),
      };
    },
    async clear(): Promise<void> {
      await api.write(URL, "DELETE").catch(explain);
    },
  };
}

export const assistantClient = createAssistantClient();
