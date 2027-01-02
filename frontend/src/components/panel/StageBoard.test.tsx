import { act, fireEvent, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { StageBoard } from "./StageBoard.tsx";
import { seedGuides, deferred } from "../../test/fakeRepository.ts";
import { formatGuideNumber, getStage, nextStage, STAGES } from "../../domain/index.ts";
import type { AdvanceInput, Guide } from "../../domain/index.ts";

const guides = seedGuides();
const moving = guides.find((guide) => guide.currentStatus === "cargo_received") ?? guides[0];
const name = formatGuideNumber(moving.trackingNumber);
const next = nextStage(moving.currentStatus) ?? "vehicle_loaded";
const column = (label: string) => screen.getByRole("list", { name: new RegExp(`^${label}`) });

function view(onAdvance: (number: string, input: AdvanceInput) => Promise<Guide>) {
  render(
    <MemoryRouter>
      <StageBoard guides={guides} onAdvance={onAdvance} />
    </MemoryRouter>,
  );
}

it("shows one column per stage with its count", () => {
  view(jest.fn());
  for (const stage of STAGES) {
    const count = guides.filter((guide) => guide.currentStatus === stage.code).length;
    expect(column(stage.label).querySelectorAll("li")).toHaveLength(count);
  }
});

it("moves the card at once with the button and asks only for the next stage", async () => {
  const pending = deferred<Guide>();
  const onAdvance = jest.fn(() => pending.promise);
  view(onAdvance);
  await userEvent.setup().click(
    screen.getByRole("button", { name: `Avanzar a ${getStage(next).shortLabel} (guía ${name})` }),
  );
  expect(onAdvance).toHaveBeenCalledWith(moving.trackingNumber, { stage: next, location: "" });
  expect(within(column(getStage(next).label)).getByText(name)).toBeInTheDocument();
});

it("returns the card and explains when the server rejects the advance", async () => {
  view(() => Promise.reject(new Error("La etapa cambió.")));
  await userEvent.setup().click(
    screen.getByRole("button", { name: new RegExp(`Avanzar a .*${name}`) }),
  );
  expect(await screen.findByRole("alert")).toHaveTextContent("La etapa cambió.");
  expect(within(column(getStage(moving.currentStatus).label)).getByText(name)).toBeInTheDocument();
});

it("accepts a drop only on the next stage", async () => {
  const onAdvance = jest.fn(() => Promise.resolve({ ...moving, currentStatus: next }));
  view(onAdvance);
  const card = screen.getByText(name).closest("li") as HTMLElement;
  fireEvent.dragStart(card);
  fireEvent.drop(column("Carga entregada"));
  expect(onAdvance).not.toHaveBeenCalled();
  expect(screen.getByRole("alert")).toHaveTextContent("Solo puede avanzar a la etapa siguiente.");
  fireEvent.dragStart(card);
  await act(async () => {
    fireEvent.drop(column(getStage(next).label));
    await Promise.resolve();
  });
  expect(onAdvance).toHaveBeenCalledTimes(1);
});
