import { useRef } from "react";
import type { ReactNode } from "react";
import { Link } from "react-router";
import { useScroll, useTransform } from "motion/react";
import type { MotionValue } from "motion/react";
import * as m from "motion/react-m";
import { ArrowRight } from "lucide-react";
import { STAGES } from "../../domain/index.ts";
import { useMediaQuery } from "../../hooks/useMediaQuery.ts";
import { cx } from "../../lib/bem.ts";

const STAGE_IMAGES = [
  "etapa-recepcion",
  "etapa-cargado",
  "etapa-liberado",
  "etapa-camino",
  "etapa-entregada",
] as const;

/** Cada tarjeta se aleja un poco cuando las siguientes la cubren. */
function Step({
  index,
  progress,
  stacked,
  children,
}: {
  index: number;
  progress: MotionValue<number>;
  stacked: boolean;
  children: ReactNode;
}) {
  const scale = useTransform(
    progress,
    [index / STAGES.length, 1],
    [1, 1 - (STAGES.length - 1 - index) * 0.035],
  );
  return (
    <m.li className="journey__step" style={stacked ? { scale } : undefined}>
      {children}
    </m.li>
  );
}

/**
 * Las cinco etapas como relato: en pantallas anchas cada tarjeta queda fija y
 * la siguiente se apila encima; sin movimiento, es una lista normal.
 */
export function StoryJourney() {
  const wide = useMediaQuery("(min-width: 1024px)");
  const reduced = useMediaQuery("(prefers-reduced-motion: reduce)");
  const stacked = wide && !reduced;
  const steps = useRef<HTMLOListElement>(null);
  const { scrollYProgress } = useScroll({
    target: steps,
    offset: ["start start", "end end"],
  });
  return (
    <section
      className={cx("journey", stacked && "journey--pinned")}
      aria-labelledby="titulo-recorrido"
    >
      <div className="container">
        <div className="journey__intro">
          <h2 id="titulo-recorrido">
            Cinco etapas. Ningún paso se queda atrás.
          </h2>
          <p>
            Cada avance tiene una etapa y un departamento responsable. Siempre
            en el mismo orden.
          </p>
          <Link to="/rastreo" className="text-link">
            Rastrear mi paquete <ArrowRight aria-hidden="true" size={18} />
          </Link>
        </div>
        <ol ref={steps} className="journey__steps">
          {STAGES.map((stage, index) => (
            <Step
              key={stage.code}
              index={index}
              progress={scrollYProgress}
              stacked={stacked}
            >
              <div className="journey__copy">
                <p className="journey__number" aria-hidden="true">
                  0{stage.order}
                </p>
                <p className="journey__department">{stage.department}</p>
                <h3>{stage.label}</h3>
                <p>{stage.description}</p>
                <div className="journey__rail" aria-hidden="true">
                  {STAGES.map((item, position) => (
                    <span
                      key={item.code}
                      className={position <= index ? "is-done" : undefined}
                    />
                  ))}
                </div>
              </div>
              <div className="journey__media">
                <img
                  src={`/media/${STAGE_IMAGES[index] ?? STAGE_IMAGES[0]}.webp`}
                  alt=""
                  width={1344}
                  height={768}
                  loading="lazy"
                />
              </div>
            </Step>
          ))}
        </ol>
      </div>
    </section>
  );
}
