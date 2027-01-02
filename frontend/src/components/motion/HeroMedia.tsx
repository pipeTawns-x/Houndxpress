import type { ReactNode, RefObject } from "react";
import { useScroll, useTransform } from "motion/react";
import * as m from "motion/react-m";
import { useMotionAllowed } from "./useMotionAllowed.ts";

/** Fondo de una portada: al bajar se queda atrás y se acerca, así el texto gana profundidad. */
export function HeroMedia({
  hero,
  className,
  children,
}: {
  hero: RefObject<HTMLElement | null>;
  className: string;
  children: ReactNode;
}) {
  const { scrollYProgress } = useScroll({
    target: hero,
    offset: ["start start", "end start"],
  });
  const y = useTransform(scrollYProgress, [0, 1], ["0%", "22%"]);
  const scale = useTransform(scrollYProgress, [0, 1], [1, 1.08]);
  const allowed = useMotionAllowed();
  return (
    <m.div
      className={className}
      aria-hidden="true"
      style={allowed ? { y, scale } : undefined}
    >
      {children}
    </m.div>
  );
}
