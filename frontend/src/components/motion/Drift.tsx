import { useRef } from "react";
import type { ReactNode } from "react";
import { useScroll, useTransform } from "motion/react";
import * as m from "motion/react-m";
import { useMotionAllowed } from "./useMotionAllowed.ts";

/** Foto que se desliza dentro de su marco mientras la sección cruza la pantalla. */
export function Drift({ children }: { children: ReactNode }) {
  const ref = useRef<HTMLDivElement>(null);
  const { scrollYProgress } = useScroll({
    target: ref,
    offset: ["start end", "end start"],
  });
  const y = useTransform(scrollYProgress, [0, 1], ["-5%", "5%"]);
  const allowed = useMotionAllowed();
  return (
    <div ref={ref} className="drift">
      <m.div
        className="drift__inner"
        style={allowed ? { y, scale: 1.12 } : undefined}
      >
        {children}
      </m.div>
    </div>
  );
}
