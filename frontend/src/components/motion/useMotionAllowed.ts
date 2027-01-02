import { useMediaQuery } from "../../hooks/useMediaQuery.ts";

/** Falso para quien pidió movimiento reducido. */
export function useMotionAllowed(): boolean {
  return !useMediaQuery("(prefers-reduced-motion: reduce)");
}
