import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes, useLocation } from "react-router";
import Access from "./Access.tsx";
import { stubGlobal } from "../test/stubGlobal.ts";

const json = (data: unknown) => new Response(JSON.stringify(data));

function Where() {
  return <p>{`en ${useLocation().pathname}`}</p>;
}

async function signIn(isStaff: boolean, from?: unknown) {
  stubGlobal(
    "fetch",
    jest.fn((url: string) =>
      Promise.resolve(json(url.endsWith("csrf/") ? { csrfToken: "t" } : { username: "ana", isStaff })),
    ),
  );
  const user = userEvent.setup();
  render(
    <MemoryRouter initialEntries={[{ pathname: "/acceso", state: { from } }]}>
      <Routes>
        <Route path="/acceso" element={<Access />} />
        <Route path="*" element={<Where />} />
      </Routes>
    </MemoryRouter>,
  );
  await user.type(screen.getByLabelText("Usuario"), "ana");
  await user.type(screen.getByLabelText("Contraseña"), "x");
  await user.click(screen.getByRole("button", { name: "Entrar" }));
}

it.each([
  [true, undefined, "/panel"],
  [false, undefined, "/mis-envios"],
  [false, "/panel", "/mis-envios"],
  [true, "/panel/registro", "/panel/registro"],
  [true, { pathname: "/panel/archivo" }, "/panel/archivo"],
  [false, "/rastreo", "/rastreo"],
  [false, "//evil.example", "/mis-envios"],
  [false, "https://evil.example/x", "/mis-envios"],
  [false, "/\\evil.example", "/mis-envios"],
  [true, "/panel/../mis-envios", "/panel"],
  [true, "/\t/evil.com", "/panel"],
])("sends staff=%s with return %j to %s", async (isStaff, from, expected) => {
  await signIn(isStaff, from);
  expect(await screen.findByText(`en ${expected}`)).toBeInTheDocument();
});
