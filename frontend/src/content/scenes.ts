import { SERVICES } from "./services.ts";

export interface Scene {
  serviceId: string;
  title: string;
  summary: string;
  /** Base del archivo en `/media`; existe en 1344 px y en 720 px (`-720`). */
  image: string;
}

const scene = (serviceId: string, image: string): Scene => {
  const service = SERVICES.find((item) => item.id === serviceId);
  if (!service) throw new Error(`Servicio desconocido: ${serviceId}`);
  return { serviceId, title: service.title, summary: service.summary, image };
};

/** Escenas de la portada: cuatro servicios reales, cada uno con su imagen. */
export const SCENES: readonly Scene[] = [
  scene("cross-border", "hero-cross-border"),
  scene("transporte-aereo", "hero-aereo"),
  scene("ultima-milla", "hero-ultima-milla"),
  scene("almacen", "hero-almacen"),
];
