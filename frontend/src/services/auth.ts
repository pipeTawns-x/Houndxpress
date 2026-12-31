import { createApiClient, readJson, record } from "./apiClient.ts";
import { RepositoryError } from "./guideRepository.ts";
import { notifySessionChanged } from "./sessionEvents.ts";

export interface StaffUser {
  username: string;
  isStaff: true;
}
function staff(value: unknown): StaffUser {
  if (!record(value) || typeof value.username !== "string" || value.isStaff !== true) {
    throw new RepositoryError("unauthorized", "Este acceso está reservado al personal autorizado.", 403);
  }
  return { username: value.username, isStaff: true };
}
/** Cualquier cuenta con sesión: personal o cliente. */
export interface SessionUser {
  username: string;
  isStaff: boolean;
}
function account(value: unknown): SessionUser {
  if (!record(value) || typeof value.username !== "string") {
    throw new RepositoryError("invalid_response", "La API no respondió con los datos de la sesión.");
  }
  return { username: value.username, isStaff: value.isStaff === true };
}
export function createAuthClient(fetchImpl?: typeof fetch) {
  const api = createApiClient(fetchImpl);
  const session = async () => account(await readJson(await api.request("/api/v1/auth/me/")));
  return {
    session,
    async me() {
      return staff(await readJson(await api.request("/api/v1/auth/me/")));
    },
    async login(username: string, password: string) {
      await api.write("/api/v1/auth/login/", "POST", { username, password });
      notifySessionChanged();
      // Only the server session check decides where this account may go.
      return session();
    },
    async logout() {
      await api.write("/api/v1/auth/logout/", "POST");
      notifySessionChanged();
    },
  };
}
export const authClient = createAuthClient();
