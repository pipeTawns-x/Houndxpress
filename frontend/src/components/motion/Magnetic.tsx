import type { PointerEvent, ReactNode } from "react";
import { useMotionValue, useSpring } from "motion/react";
import * as m from "motion/react-m";
import { useMediaQuery } from "../../hooks/useMediaQuery.ts";

const PULL = 0.25;
const SPRING = { stiffness: 220, damping: 18, mass: 0.4 };

/** El botón principal se acerca al puntero. Solo con ratón y sin movimiento reducido. */
export function Magnetic({ children }: { children: ReactNode }) {
  const enabled = useMediaQuery(
    "(hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference)",
  );
  const pullX = useMotionValue(0);
  const pullY = useMotionValue(0);
  const x = useSpring(pullX, SPRING);
  const y = useSpring(pullY, SPRING);
  function follow(event: PointerEvent<HTMLDivElement>) {
    if (!enabled) return;
    const box = event.currentTarget.getBoundingClientRect();
    pullX.set((event.clientX - box.left - box.width / 2) * PULL);
    pullY.set((event.clientY - box.top - box.height / 2) * PULL);
  }
  function release() {
    pullX.set(0);
    pullY.set(0);
  }
  return (
    <div className="magnetic" onPointerMove={follow} onPointerLeave={release}>
      <m.div style={{ x, y }}>{children}</m.div>
    </div>
  );
}
