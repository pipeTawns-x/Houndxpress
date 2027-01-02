import { screen } from "@testing-library/react";
import { renderApp, createTestRepository } from "../test/renderApp.tsx";

it("registers a guide with its optional customer account and product", async () => {
  const repository = createTestRepository();
  const create = jest.spyOn(repository, "create");
  const { user } = await renderApp("/panel/alta", repository);
  await screen.findByRole("form", { name: "Registrar guía" });
  await user.click(screen.getByRole("button", { name: "Generar" }));
  await user.type(screen.getByLabelText("Origen"), "Miami, Florida");
  await user.type(screen.getByLabelText("Destino"), "Monterrey, Nuevo León");
  await user.type(screen.getByLabelText("Destinatario"), "Tienda Norte");
  await user.type(screen.getByLabelText(/Cuenta del cliente/), " cliente.demo ");
  await user.type(screen.getByLabelText(/Producto/), "Cafetera");
  await user.click(screen.getByRole("button", { name: "Registrar guía" }));
  expect(create).toHaveBeenCalledWith(
    expect.objectContaining({ customer: "cliente.demo", description: "Cafetera" }),
  );
  await screen.findByText("Guía registrada.");
});

it("shows the owner and the product in the list, and finds by them", async () => {
  const repository = createTestRepository();
  const [first] = await repository.list();
  if (!first) throw new Error("sin guías");
  jest
    .spyOn(repository, "list")
    .mockResolvedValue([{ ...first, customer: "cliente.demo", description: "Audífonos" }]);
  const { user } = await renderApp("/panel/registro", repository);
  await screen.findByRole("table");
  expect(screen.getAllByText("Audífonos · cliente.demo").length).toBeGreaterThan(0);
  await user.type(screen.getByRole("searchbox"), "audifonos");
  expect(screen.getAllByRole("row")).toHaveLength(2);
});
