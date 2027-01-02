import { screen, within } from "@testing-library/react";
import { renderApp } from "../test/renderApp.tsx";

const rows = () => screen.getAllByRole("row").slice(1);
const text = (selector: string) => rows().map((row) => row.querySelector(selector)?.textContent ?? "");

async function open() {
  const utils = await renderApp("/panel/registro");
  await screen.findByRole("table");
  return utils;
}

it("sorts by destination and by oldest update", async () => {
  const { user } = await open();
  // Puede haber empates de fecha: se comparan las fechas, no el orden entre guías empatadas.
  const recent = text(".guides-table__cell--date");
  await user.selectOptions(screen.getByLabelText("Ordenar por"), "oldest");
  expect(text(".guides-table__cell--date")).toEqual([...recent].reverse());
  await user.selectOptions(screen.getByLabelText("Ordenar por"), "destination");
  const destinations = rows().map((row) => row.querySelector(".guides-table__route")?.lastChild?.textContent ?? "");
  expect(destinations).toEqual([...destinations].sort((a, b) => a.localeCompare(b, "es")));
});

it("filters by service level", async () => {
  const { user } = await open();
  const total = rows().length;
  await user.selectOptions(screen.getByLabelText("Servicio"), "priority");
  const services = text(".guides-table__service");
  expect(services.length).toBeGreaterThan(0);
  expect(services.length).toBeLessThan(total);
  expect(new Set(services).size).toBe(1);
});

it("switches between the list and the board without losing the guides", async () => {
  const { user } = await open();
  const total = rows().length;
  await user.click(screen.getByRole("button", { name: "Tablero" }));
  const board = screen.getByRole("group", { name: "Tablero por etapas" });
  expect(within(board).getAllByRole("listitem")).toHaveLength(total);
  await user.click(screen.getByRole("button", { name: "Lista" }));
  expect(rows()).toHaveLength(total);
});
