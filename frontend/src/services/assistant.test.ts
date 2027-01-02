import { createAssistantClient } from "./assistant.ts";

it("says the assistant is unavailable instead of asking for a tracking number", async () => {
  const notFound = () => Promise.resolve(new Response("{}", { status: 404 }));
  await expect(createAssistantClient(notFound).history()).rejects.toThrow(
    "El asistente no está disponible en este momento.",
  );
});
