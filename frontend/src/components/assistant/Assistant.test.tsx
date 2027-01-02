import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { AssistantProvider } from "./AssistantProvider.tsx";
import { useAssistant } from "./assistantContext.ts";
import { notifySessionChanged } from "../../services/sessionEvents.ts";
import { stubGlobal } from "../../test/stubGlobal.ts";

const json = (data: unknown, status = 200) => new Response(JSON.stringify(data), { status });
const card = {
  trackingNumber: "2148213907650312",
  description: "Audífonos inalámbricos",
  destination: "Monterrey, N.L.",
  currentStatus: "vehicle_in_transit",
  lastLocation: "Laredo, TX",
  lastMovementAt: "2026-12-30T15:00:00Z",
  daysWithoutMovement: 1,
  stalled: false,
};
const answer = {
  message: "¿Qué pasó con mi pedido?",
  reply: '<img src=x onerror=alert(1)> [enlace](https://evil.example)',
  guides: [card],
  borderWait: null,
  notice: "Respuesta generada con reglas.",
  mode: "rules",
};

type Handler = (url: string, init?: RequestInit) => Response | Promise<Response>;
// El botón real vive en el encabezado; aquí basta con uno que abra el asistente.
function Opener() {
  const { openAssistant } = useAssistant();
  return (
    <button type="button" onClick={() => openAssistant()}>
      Abrir asistente
    </button>
  );
}

function api(post: Handler = () => json(answer), signedIn = true, history: unknown[] = []) {
  const calls: { url: string; method: string; body: unknown }[] = [];
  stubGlobal(
    "fetch",
    jest.fn(async (url: string, init?: RequestInit) => {
      const method = init?.method ?? "GET";
      calls.push({ url, method, body: init?.body });
      if (url.endsWith("auth/me/"))
        return signedIn ? json({ username: "lucia", isStaff: false }) : json({ detail: "no" }, 403);
      if (url.endsWith("csrf/")) return json({ csrfToken: "t" });
      if (method === "GET") return json({ messages: history });
      if (method === "DELETE") return new Response(null, { status: 204 });
      return post(url, init);
    }),
  );
  return calls;
}

async function open() {
  const user = userEvent.setup();
  render(
    <MemoryRouter>
      <AssistantProvider>
        <Opener />
      </AssistantProvider>
    </MemoryRouter>,
  );
  await user.click(screen.getByRole("button", { name: "Abrir asistente" }));
  return user;
}

it("offers sign in and public tracking when there is no session", async () => {
  api(undefined, false);
  await open();
  expect(await screen.findByRole("link", { name: "Iniciar sesión" })).toHaveAttribute("href", "/acceso");
  expect(screen.getByRole("link", { name: "Rastrear sin sesión" })).toHaveAttribute("href", "/rastreo");
  expect(screen.queryByRole("textbox")).not.toBeInTheDocument();
});

it("suggests questions when empty, then answers with plain text, a card and the notice", async () => {
  const calls = api();
  const user = await open();
  await user.click(await screen.findByRole("button", { name: "¿Qué pasó con mi pedido?" }));
  const log = screen.getByRole("log");
  expect(await within(log).findByText(answer.reply)).toBeInTheDocument();
  expect(log.querySelector("img")).toBeNull();
  expect(within(log).queryByRole("link")).not.toBeInTheDocument();
  expect(within(log).getByText("Audífonos inalámbricos")).toBeInTheDocument();
  expect(within(log).getByRole("img", { name: "Etapa 4 de 5: Vehículo en camino" })).toBeInTheDocument();
  expect(screen.getByText("Respuesta generada con reglas.")).toBeInTheDocument();
  expect(calls.find((call) => call.method === "POST")?.body).toBe(
    JSON.stringify({ message: "¿Qué pasó con mi pedido?" }),
  );
  expect(window.localStorage).toHaveLength(0);
});

it("announces loading and explains a rate limit", async () => {
  let release: (response: Response) => void = () => undefined;
  api(() => new Promise<Response>((resolve) => (release = resolve)));
  const user = await open();
  await user.type(await screen.findByRole("textbox"), "hola{Enter}");
  expect(await screen.findByText(/Consultando tus pedidos/)).toBeInTheDocument();
  await act(() => Promise.resolve(release(json({ detail: "x" }, 429))));
  expect(await screen.findByRole("alert")).toHaveTextContent("Espera un momento");
});

it("lets the customer retry after a failure", async () => {
  let attempts = 0;
  api(() => (attempts++ === 0 ? json({}, 500) : json(answer)));
  const user = await open();
  await user.type(await screen.findByRole("textbox"), "hola{Enter}");
  await user.click(await screen.findByRole("button", { name: "Reintentar" }));
  expect(await screen.findByText(answer.reply)).toBeInTheDocument();
  expect(attempts).toBe(2);
});

it("closes with Escape and gives focus back to the launcher", async () => {
  api();
  const user = await open();
  await screen.findByRole("textbox");
  await user.keyboard("{Escape}");
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Abrir asistente" })).toHaveFocus();
});

it("deletes the conversation on request", async () => {
  const calls = api(undefined, true, [
    { role: "assistant", text: "Respuesta anterior", guides: [], createdAt: "2026-12-30T15:00:00Z" },
  ]);
  const user = await open();
  expect(await screen.findByText("Respuesta anterior")).toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "Borrar conversación" }));
  await waitFor(() => expect(screen.queryByText("Respuesta anterior")).not.toBeInTheDocument());
  expect(calls.some((call) => call.method === "DELETE")).toBe(true);
});

it("forgets the conversation when the session changes", async () => {
  api(undefined, true, [
    { role: "customer", text: "Mensaje de otra cuenta", guides: [], createdAt: "2026-12-30T15:00:00Z" },
  ]);
  await open();
  expect(await screen.findByText("Mensaje de otra cuenta")).toBeInTheDocument();
  act(() => notifySessionChanged());
  expect(screen.queryByText("Mensaje de otra cuenta")).not.toBeInTheDocument();
});

it("replaces the customer's bubble with the covered message the server returns", async () => {
  api(() => json({ ...answer, message: "mi tarjeta es [oculto]" }));
  const user = await open();
  await user.type(await screen.findByRole("textbox"), "mi tarjeta es 4111111111111111{Enter}");
  const log = screen.getByRole("log");
  expect(await within(log).findByText("mi tarjeta es [oculto]")).toBeInTheDocument();
  expect(within(log).queryByText(/4111111111111111/)).not.toBeInTheDocument();
});

it("names the per-minute limit on a 429", async () => {
  api(() => json({ detail: "x" }, 429));
  const user = await open();
  await user.type(await screen.findByRole("textbox"), "hola{Enter}");
  expect(await screen.findByRole("alert")).toHaveTextContent("20 mensajes por minuto");
});
