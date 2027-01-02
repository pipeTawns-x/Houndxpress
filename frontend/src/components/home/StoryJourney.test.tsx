import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { StoryJourney } from "./StoryJourney.tsx";
import { STAGES } from "../../domain/index.ts";
import { stubGlobal } from "../../test/stubGlobal.ts";

const view = () =>
  render(
    <MemoryRouter>
      <StoryJourney />
    </MemoryRouter>,
  );

function media(reduced: boolean) {
  stubGlobal("matchMedia", (query: string) => ({
    matches: query.includes("reduce") ? reduced : true,
    addEventListener: () => undefined,
    removeEventListener: () => undefined,
  }));
}

it("tells the five stages in order, each with its department and own image", () => {
  view();
  const items = screen.getAllByRole("listitem");
  expect(items).toHaveLength(5);
  STAGES.forEach((stage, index) => {
    expect(items[index]).toHaveTextContent(stage.label);
    expect(items[index]).toHaveTextContent(stage.department);
  });
  const sources = items.map((item) => item.querySelector("img")?.getAttribute("src"));
  expect(new Set(sources).size).toBe(5);
});

it("pins the story only on wide screens that allow motion", () => {
  media(false);
  const { container, unmount } = view();
  expect(container.querySelector(".journey--pinned")).not.toBeNull();
  unmount();
  media(true);
  expect(view().container.querySelector(".journey--pinned")).toBeNull();
});
