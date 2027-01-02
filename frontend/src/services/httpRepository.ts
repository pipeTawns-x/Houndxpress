import { isGuide, normalizeGuideNumber } from "../domain/index.ts";
import type { Guide, ApiGuideSummary } from "../domain/types.ts";
import { RepositoryError } from "./guideRepository.ts";
import type { GuideRepository } from "./guideRepository.ts";
import type { AxiosResponse } from "axios";
import { API_URL, createApiClient, readJson, record } from "./apiClient.ts";

const GUIDES = "/guides/";
export interface HttpRepositoryOptions {
  fetchImpl?: typeof fetch;
}
export function createHttpRepository(options: HttpRepositoryOptions = {}): GuideRepository {
  const api = createApiClient(options.fetchImpl);
  const path = (number: string) => `${GUIDES}${encodeURIComponent(normalizeGuideNumber(number))}/`;
  function guide(response: AxiosResponse<unknown>): Guide {
    const data = readJson(response);
    if (!isGuide(data))
      throw new RepositoryError("invalid_response", "La API respondió con una guía que no se reconoce.");
    return data;
  }
  async function listFrom(start: string): Promise<Guide[]> {
      const items: Guide[] = [];
      let url: string | null = `${API_URL}${start}`;
      const visited = new Set<string>();
      while (url) {
        const parsed = new URL(url, window.location.origin);
        const expected = new URL(`${API_URL}${GUIDES}`, window.location.origin);
        if (
          parsed.origin !== expected.origin ||
          parsed.pathname !== expected.pathname ||
          visited.has(parsed.href)
        ) {
          throw new RepositoryError("invalid_response", "La paginación de la API no es válida.");
        }
        visited.add(parsed.href);
        const data = readJson(await api.request(`${GUIDES}${parsed.search}`));
        const results = record(data) ? data.results : data;
        if (!Array.isArray(results) || !results.every(isGuide))
          throw new RepositoryError("invalid_response", "La API respondió con una lista que no se reconoce.");
        items.push(...results);
        url = record(data) && typeof data.next === "string" ? data.next : null;
      }
      return items;
  }
  return {
    list() {
      return listFrom(GUIDES);
    },
    async get(number) {
      try {
        return guide(await api.request(path(number)));
      } catch (error) {
        if (error instanceof RepositoryError && error.status === 404) return null;
        throw error;
      }
    },
    async create(input) {
      return guide(
        await api.write(GUIDES, "POST", {
          ...input,
          trackingNumber: normalizeGuideNumber(input.trackingNumber),
        }),
      );
    },
    async advance(number, input) {
      if (!input.stage) throw new RepositoryError("rejected", "Indica la siguiente etapa de la guía.");
      return guide(await api.write(path(number), "PUT", { stage: input.stage, location: input.location }));
    },
    async archive(number) {
      await api.write(path(number), "DELETE");
    },
    listArchived() {
      return listFrom(`${GUIDES}?archived=true`);
    },
    async summary() {
      const data = readJson(await api.request(`${GUIDES}summary/`));
      const fields = ["total", "active", "inTransit", "delivered", "withAlert"] as const;
      if (
        !record(data) ||
        !fields.every((key) => typeof data[key] === "number" && Number.isInteger(data[key]) && data[key] >= 0)
      )
        throw new RepositoryError("invalid_response", "El resumen de la API no es válido.");
      return data as unknown as ApiGuideSummary;
    },
  };
}
