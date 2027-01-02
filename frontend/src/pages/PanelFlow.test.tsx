import { screen, within } from "@testing-library/react";
import { createHttpRepository } from "../services/httpRepository.ts";
import { validateNewGuideInput } from "../domain/index.ts";
import { renderApp } from "../test/renderApp.tsx";
import { stubGlobal } from "../test/stubGlobal.ts";
import type { Guide } from "../domain/types.ts";

const json = (data: unknown, status = 200) => new Response(JSON.stringify(data), { status });
const stamp = "2026-12-31T12:00:00Z";

/** Minimal in-memory stand-in for the Django guide API, over the real HTTP repository. */
function fakeApi() {
  const guides: Guide[] = [];
  const respond = (url: string, init?: RequestInit) => {
    const method = init?.method ?? "GET";
    if (url.endsWith("csrf/")) return json({ csrfToken: "t" });
    const body = typeof init?.body === "string" ? (JSON.parse(init.body) as Record<string, string>) : {};
    if (url === "/api/v1/guides/" && method === "POST") {
      if (guides.some((guide) => guide.trackingNumber === body.trackingNumber))
        return json({ code: "duplicate" }, 409);
      const guide = {
        ...body,
        createdAt: stamp,
        currentStatus: "cargo_received",
        history: [{ stage: "cargo_received", timestamp: stamp, location: "" }],
      } as unknown as Guide;
      guides.push(guide);
      return json(guide, 201);
    }
    if (method === "PUT") {
      const guide = guides.find((item) => url.includes(item.trackingNumber));
      if (!guide) return json({}, 404);
      guide.currentStatus = body.stage as Guide["currentStatus"];
      guide.history.push({ stage: guide.currentStatus, timestamp: stamp, location: "" });
      return json(guide);
    }
    return json({ next: null, previous: null, results: guides });
  };
  stubGlobal(
    "fetch",
    jest.fn((url: string, init?: RequestInit) => Promise.resolve(respond(url, init))),
  );
}

function count(label: string) {
  const summary = screen.getByRole("region", { name: "Resumen" });
  return within(summary).getByText(label).previousElementSibling?.textContent;
}

async function register(user: Awaited<ReturnType<typeof renderApp>>["user"]) {
  const form = await screen.findByRole("form", { name: "Registrar guía" });
  await user.type(within(form).getByLabelText("Número de guía"), "2148213907650312");
  await user.type(within(form).getByLabelText("Origen"), "Laredo, Texas");
  await user.type(within(form).getByLabelText("Destino"), "Monterrey");
  await user.type(within(form).getByLabelText("Destinatario"), "Laura");
  await user.click(within(form).getByRole("button", { name: "Registrar guía" }));
}

it("moves the panel counters after a POST and a PUT without reloading", async () => {
  fakeApi();
  const { user } = await renderApp("/panel/alta", createHttpRepository());
  const nav = () => screen.getByRole("navigation", { name: "Operaciones" });
  await register(user);
  expect(await screen.findByText("Guía registrada.")).toBeInTheDocument();

  await user.click(within(nav()).getByRole("link", { name: "Resumen" }));
  expect(await screen.findByRole("region", { name: "Resumen" })).toBeInTheDocument();
  expect([count("Activas"), count("En tránsito"), count("Entregadas")]).toEqual(["1", "0", "0"]);

  await user.click(within(nav()).getByRole("link", { name: "Registro de guías" }));
  for (const next of ["Cargado", "Liberado", "En camino"]) {
    await user.click(await screen.findByRole("button", { name: new RegExp(`Avanzar a ${next}`) }));
  }
  await user.click(within(nav()).getByRole("link", { name: "Resumen" }));
  expect([count("Activas"), count("En tránsito"), count("Entregadas")]).toEqual(["1", "1", "0"]);
});

it("explains a duplicate number next to its field", async () => {
  fakeApi();
  const { user } = await renderApp("/panel/alta", createHttpRepository());
  await register(user);
  await screen.findByText("Guía registrada.");
  await register(user);
  expect(await screen.findByText(/Ya existe una guía con ese número/)).toBeInTheDocument();
});

it("uses the same length limits as the backend", () => {
  const base = { trackingNumber: "2148213907650312", recipient: "Laura", serviceLevel: "standard" as const };
  expect(validateNewGuideInput({ ...base, origin: "a".repeat(100), destination: "b".repeat(100) })).toEqual({});
  expect(Object.keys(validateNewGuideInput({ ...base, origin: "a".repeat(101), destination: " " }))).toEqual([
    "origin",
    "destination",
  ]);
});
