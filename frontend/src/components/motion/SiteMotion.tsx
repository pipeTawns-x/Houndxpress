import { useEffect } from "react";
import type { ReactNode } from "react";
import { domAnimation, LazyMotion } from "motion/react";
import { useMediaQuery } from "../../hooks/useMediaQuery.ts";

/** Movimiento del sitio público: las funciones de Motion y el desplazamiento suave de Lenis. */
export function SiteMotion({ children }: { children: ReactNode }) {
  useSmoothScroll();
  return (
    <LazyMotion features={domAnimation} strict>
      {children}
    </LazyMotion>
  );
}

/** Solo con ratón o trackpad y sin movimiento reducido: en pantallas táctiles manda el sistema. */
function useSmoothScroll() {
  const enabled = useMediaQuery(
    "(hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference)",
  );
  useEffect(() => {
    if (!enabled) return;
    let stopped = false;
    let stop = () => {
      stopped = true;
    };
    void import("lenis")
      .then(({ default: Lenis }) => {
        if (stopped) return;
        const lenis = new Lenis({
          autoRaf: true,
          lerp: 0.12,
          allowNestedScroll: true,
          stopInertiaOnNavigate: true,
          // Con un menú o un diálogo abierto (`useScrollLock`), la página no se mueve.
          virtualScroll: () => document.body.style.overflow !== "hidden",
        });
        stop = () => {
          lenis.destroy();
        };
      })
      // Sin Lenis queda el desplazamiento normal del navegador.
      .catch(() => undefined);
    return () => {
      stop();
    };
  }, [enabled]);
}
