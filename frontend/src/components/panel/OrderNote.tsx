import type { Guide } from "../../domain/index.ts";

/** Producto y cuenta del cliente, cuando la guía los tiene. */
export function OrderNote({ guide }: { guide: Guide }) {
  const note = [guide.description, guide.customer].filter(Boolean).join(" · ");
  return note ? <span className="order-note">{note}</span> : null;
}
