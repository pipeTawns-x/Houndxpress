import { createApiClient, readJson, record } from "./apiClient.ts";
import { parseCard } from "./assistant.ts";
import type { OrderCardData } from "./assistant.ts";
import { RepositoryError } from "./guideRepository.ts";

export interface MyGuide extends OrderCardData {
  origin: string;
}

export function createMyGuidesClient(fetchImpl?: typeof fetch) {
  const api = createApiClient(fetchImpl);
  return {
    async list(): Promise<MyGuide[]> {
      const body = await readJson(await api.request("/api/v1/me/guides/"));
      if (!record(body) || !Array.isArray(body.results)) {
        throw new RepositoryError("invalid_response", "No pudimos leer tus envíos.");
      }
      return body.results.map((item) => ({
        ...parseCard(item),
        origin: record(item) && typeof item.origin === "string" ? item.origin : "",
      }));
    },
  };
}

export const myGuidesClient = createMyGuidesClient();
