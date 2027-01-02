import { act, fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { HeroScenes } from "./HeroScenes.tsx";
import { stubGlobal } from "../../test/stubGlobal.ts";

const pressed = () => screen.getByRole("button", { pressed: true, name: /escena/i });
const hero = () => screen.getByRole("region", { name: "Escenas de servicio" });

function reducedMotion() {
  stubGlobal("matchMedia", (query: string) => ({
    matches: query.includes("reduce"),
    addEventListener: () => undefined,
    removeEventListener: () => undefined,
  }));
}

it("switches scenes from the thumbnails and reports the position", async () => {
  const user = userEvent.setup();
  render(<HeroScenes />);
  expect(pressed()).toHaveAccessibleName("Escena 1: Cross border");
  await user.click(screen.getByRole("button", { name: "Escena 3: Última milla" }));
  expect(pressed()).toHaveAccessibleName("Escena 3: Última milla");
  expect(screen.getByText("3 de 4")).toBeInTheDocument();
});

it("moves with arrow keys and wraps around", async () => {
  const user = userEvent.setup();
  render(<HeroScenes />);
  pressed().focus();
  await user.keyboard("{ArrowLeft}");
  expect(pressed()).toHaveAccessibleName("Escena 4: Almacén");
  expect(pressed()).toHaveFocus();
  await user.keyboard("{ArrowRight}");
  expect(pressed()).toHaveAccessibleName("Escena 1: Cross border");
});

it("advances when the progress bar ends, unless paused", async () => {
  const user = userEvent.setup();
  render(<HeroScenes />);
  fireEvent.animationEnd(screen.getByTestId("scene-progress"));
  expect(screen.getByText("2 de 4")).toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "Pausar escenas" }));
  expect(hero()).toHaveAttribute("data-playing", "false");
  fireEvent.animationEnd(screen.getByTestId("scene-progress"));
  expect(screen.getByText("2 de 4")).toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "Reanudar escenas" }));
  expect(hero()).toHaveAttribute("data-playing", "true");
});

it("does not play by itself with reduced motion", () => {
  reducedMotion();
  render(<HeroScenes />);
  expect(hero()).toHaveAttribute("data-playing", "false");
  expect(screen.queryByRole("button", { name: /pausar escenas/i })).not.toBeInTheDocument();
});

it("stops while off screen", () => {
  let report: (entries: { isIntersecting: boolean }[]) => void = () => undefined;
  stubGlobal(
    "IntersectionObserver",
    class {
      constructor(callback: typeof report) {
        report = callback;
      }
      observe() {}
      disconnect() {}
    },
  );
  render(<HeroScenes />);
  act(() => report([{ isIntersecting: false }]));
  expect(hero()).toHaveAttribute("data-playing", "false");
  act(() => report([{ isIntersecting: true }]));
  expect(hero()).toHaveAttribute("data-playing", "true");
});
