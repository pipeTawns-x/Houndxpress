import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { StoryJourney } from "../home/StoryJourney.tsx";
import { stubGlobal } from "../../test/stubGlobal.ts";
import { Reveal } from "./Reveal.tsx";
import { ScrollWords } from "./ScrollWords.tsx";
import { SiteMotion } from "./SiteMotion.tsx";

const mockDestroy = jest.fn();
const mockLenis = jest.fn();
jest.mock("lenis", () => ({
  __esModule: true,
  default: class {
    constructor(options: unknown) {
      mockLenis(options);
    }
    destroy = mockDestroy;
  },
}));

function media(matches: (query: string) => boolean) {
  stubGlobal("matchMedia", (query: string) => ({
    matches: matches(query),
    addEventListener: () => undefined,
    removeEventListener: () => undefined,
  }));
}
const mouse = (query: string) =>
  query.includes("pointer: fine") || query.includes("min-width");
const reduced = (query: string) =>
  query.includes("motion: reduce") || query.includes("min-width");

beforeEach(() => {
  mockLenis.mockClear();
  mockDestroy.mockClear();
});

it("leaves everything in place for people who asked for reduced motion", () => {
  media(reduced);
  const { container } = render(
    <MemoryRouter>
      <SiteMotion>
        <Reveal>Contenido</Reveal>
        <ScrollWords id="t" text="Una red" />
        <StoryJourney />
      </SiteMotion>
    </MemoryRouter>,
  );
  expect(container.querySelector("[style]")).toBeNull();
  expect(mockLenis).not.toHaveBeenCalled();
});

it("keeps the heading readable as one sentence", () => {
  media(mouse);
  render(
    <SiteMotion>
      <ScrollWords id="t" text="Una red para tu ecommerce." />
    </SiteMotion>,
  );
  expect(
    screen.getByRole("heading", { name: "Una red para tu ecommerce." }),
  ).toBeInTheDocument();
});

it("smooths the scroll with a mouse, stands still while the page is locked and cleans up", async () => {
  media(mouse);
  const { unmount } = render(<SiteMotion>x</SiteMotion>);
  await waitFor(() => {
    expect(mockLenis).toHaveBeenCalledTimes(1);
  });
  const { virtualScroll } = (
    mockLenis.mock.calls[0] as [{ virtualScroll: () => boolean }]
  )[0];
  expect(virtualScroll()).toBe(true);
  document.body.style.overflow = "hidden";
  expect(virtualScroll()).toBe(false);
  document.body.style.overflow = "";
  unmount();
  expect(mockDestroy).toHaveBeenCalledTimes(1);
});

it("does not touch the scroll on touch screens", () => {
  media(() => false);
  render(<SiteMotion>x</SiteMotion>);
  expect(mockLenis).not.toHaveBeenCalled();
});
