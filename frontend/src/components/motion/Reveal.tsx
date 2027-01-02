import type { ReactNode } from "react";
import * as m from "motion/react-m";
import { useMotionAllowed } from "./useMotionAllowed.ts";

const EXPO = [0.16, 1, 0.3, 1] as const;

interface RevealProps {
  as?: "div" | "li";
  /** Lugar en su grupo: cada uno entra un poco después del anterior. */
  index?: number;
  className?: string;
  children: ReactNode;
}

/** Entra una sola vez, al llegar a la pantalla. Con movimiento reducido ya está en su lugar. */
export function Reveal({
  as = "div",
  index = 0,
  className,
  children,
}: RevealProps) {
  const Plain = as;
  const Moving = as === "li" ? m.li : m.div;
  if (!useMotionAllowed())
    return <Plain className={className}>{children}</Plain>;
  return (
    <Moving
      className={className}
      initial={{ opacity: 0, y: 48 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, amount: 0.15 }}
      transition={{
        duration: 0.9,
        delay: Math.min(index, 5) * 0.08,
        ease: EXPO,
      }}
    >
      {children}
    </Moving>
  );
}
