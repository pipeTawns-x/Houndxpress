import { act, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router";
import { AssistantProvider } from "../components/assistant/AssistantProvider.tsx";
import MyShipments from "./MyShipments.tsx";
import { notifySessionChanged } from "../services/sessionEvents.ts";
import { stubGlobal } from "../test/stubGlobal.ts";

const json = (data: unknown, status = 200) => new Response(JSON.stringify(data), { status });
const guide = {
  trackingNumber: "2148213907650312",
  description: "Audífonos inalámbricos",
  destination: "Monterrey, N.L.",
  origin: "Laredo, TX",
  serviceLevel: "standard",
  createdAt: "2026-12-28T15:00:00Z",
  currentStatus: "vehicle_loaded",
  lastLocation: "Laredo, TX",
  lastMovementAt: "2026-12-29T15:00:00Z",
  daysWithoutMovement: 2,
  stalled: true,
  history: [{ stage: "cargo_received", timestamp: "2026-12-28T15:00:00Z", location: "Laredo, TX" }],
};

function view(me: () => Response) {
  stubGlobal("fetch", jest.fn((url: string) => Promise.resolve(url.includes("me/guides") ? me() : json({ messages: [], username: "lucia", isStaff: false }))));
  render(
    <MemoryRouter initialEntries={["/mis-envios"]}>
      <AssistantProvider>
        <Routes>
          <Route path="/mis-envios" element={<MyShipments />} />
          <Route path="/acceso" element={<h1>Pantalla de acceso</h1>} />
        </Routes>
      </AssistantProvider>
    </MemoryRouter>,
  );
}

it("lists the customer's guides and opens the assistant about one of them", async () => {
  view(() => json({ next: null, previous: null, results: [guide] }));
  expect(await screen.findByRole("heading", { name: "Audífonos inalámbricos" })).toBeInTheDocument();
  await userEvent.setup().click(screen.getByRole("button", { name: /hablar con el asistente/i }));
  expect(await screen.findByRole("textbox")).toHaveValue("¿Qué pasó con mi pedido 2148 2139 0765 0312?");
});

it("shows an empty state", async () => {
  view(() => json({ next: null, previous: null, results: [] }));
  expect(await screen.findByText("Todavía no tienes envíos en tu cuenta.")).toBeInTheDocument();
});

it("sends visitors without a session to sign in", async () => {
  view(() => json({ detail: "no" }, 403));
  expect(await screen.findByRole("heading", { name: "Pantalla de acceso" })).toBeInTheDocument();
});

it("offers a retry when the list fails", async () => {
  view(() => json({}, 500));
  expect(await screen.findByRole("button", { name: "Reintentar" })).toBeInTheDocument();
});

it("drops what is on screen when the account changes", async () => {
  let results = [guide];
  view(() => json({ next: null, previous: null, results }));
  await screen.findByRole("heading", { name: "Audífonos inalámbricos" });
  results = [{ ...guide, description: "Lámpara de mesa" }];
  act(() => {
    notifySessionChanged();
  });
  expect(screen.queryByText("Audífonos inalámbricos")).not.toBeInTheDocument();
  expect(await screen.findByRole("heading", { name: "Lámpara de mesa" })).toBeInTheDocument();
});
