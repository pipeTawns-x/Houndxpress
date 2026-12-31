import { Link } from "react-router";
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

/**
 * Las cinco etapas como relato: en pantallas anchas cada tarjeta queda fija y
 * la siguiente se apila encima; sin movimiento, es una lista normal.
 */
export function StoryJourney() {
  const wide = useMediaQuery("(min-width: 1024px)");
  const reduced = useMediaQuery("(prefers-reduced-motion: reduce)");
  return (
    <section
      className={cx("journey", wide && !reduced && "journey--pinned")}
      aria-labelledby="titulo-recorrido"
    >
      <div className="container">
        <div className="journey__intro">
          <h2 id="titulo-recorrido">Cinco etapas. Ningún paso se queda atrás.</h2>
          <p>Cada avance tiene una etapa y un departamento responsable. Siempre en el mismo orden.</p>
          <Link to="/rastreo" className="text-link">
            Rastrear mi paquete <ArrowRight aria-hidden="true" size={18} />
          </Link>
        </div>
        <ol className="journey__steps">
          {STAGES.map((stage, index) => (
            <li key={stage.code} className="journey__step">
              <div className="journey__copy">
                <p className="journey__number" aria-hidden="true">
                  0{stage.order}
                </p>
                <p className="journey__department">{stage.department}</p>
                <h3>{stage.label}</h3>
                <p>{stage.description}</p>
                <div className="journey__rail" aria-hidden="true">
                  {STAGES.map((item, position) => (
                    <span key={item.code} className={position <= index ? "is-done" : undefined} />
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
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
