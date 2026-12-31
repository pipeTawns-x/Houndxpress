import { createAssistantClient } from "./assistant.ts";

it("says the assistant is unavailable instead of asking for a tracking number", async () => {
  const notFound = (() =>
    Promise.resolve({ ok: false, status: 404, json: () => Promise.resolve({}) })) as unknown as typeof fetch;
  await expect(createAssistantClient(notFound).history()).rejects.toThrow(
    "El asistente no está disponible en este momento.",
  );
});
