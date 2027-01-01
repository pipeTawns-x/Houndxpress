import { useRef, useState } from "react";
import { Link } from "react-router";
import { ArrowRight, Plus, X } from "lucide-react";
import { SERVICES } from "../../content/services.ts";
import type { Service } from "../../content/services.ts";
import { useModalBehavior } from "../../hooks/useModalBehavior.ts";
import { Reveal } from "../motion/Reveal.tsx";
import { useScrollLock } from "../../hooks/useScrollLock.ts";

const IMAGES: Record<string, string> = {
  "cross-border": "detalle-cross-border",
  "transporte-aereo": "detalle-aereo",
  "logistica-inversa": "detalle-inversa",
  "ultima-milla": "detalle-ultima-milla",
  almacen: "detalle-almacen",
};
const image = (service: Service) =>
  `/media/${IMAGES[service.id] ?? "detalle-almacen"}.webp`;

/** Los cinco servicios en mosaico; cada uno abre su detalle para compararlos. */
export function ServiceBento() {
  const [openId, setOpenId] = useState<string | null>(null);
  const open = SERVICES.find((service) => service.id === openId);
  return (
    <section className="bento container" aria-labelledby="servicios-inicio">
      <div className="bento__heading">
        <h2 id="servicios-inicio">Tu operación. Sin fronteras.</h2>
        <Link to="/servicios" className="text-link">
          Conocer todos los servicios
        </Link>
      </div>
      <ul className="bento__grid" aria-label="Servicios de logística">
        {SERVICES.map((service, index) => (
          <Reveal
            as="li"
            key={service.id}
            index={index}
            className="bento__item"
          >
            <img
              src={image(service)}
              alt=""
              width={1344}
              height={768}
              loading="lazy"
            />
            <div className="bento__text">
              <p>{service.kicker}</p>
              <h3>{service.title}</h3>
              <p>{service.summary}</p>
            </div>
            <button
              type="button"
              className="bento__open"
              aria-haspopup="dialog"
              onClick={() => {
                setOpenId(service.id);
              }}
            >
              <span className="visually-hidden">
                Ver detalle de {service.title}
              </span>
              <Plus size={20} aria-hidden="true" />
            </button>
          </Reveal>
        ))}
      </ul>
      {open ? (
        <ServiceDialog
          service={open}
          onClose={() => {
            setOpenId(null);
          }}
        />
      ) : null}
    </section>
  );
}

function ServiceDialog({
  service,
  onClose,
}: {
  service: Service;
  onClose: () => void;
}) {
  const ref = useRef<HTMLDivElement>(null);
  useModalBehavior(ref, onClose);
  useScrollLock(true);
  return (
    <div className="bento-dialog">
      <div
        className="bento-dialog__backdrop"
        onClick={onClose}
        aria-hidden="true"
      />
      <div
        ref={ref}
        className="bento-dialog__panel"
        role="dialog"
        aria-modal="true"
        aria-labelledby="detalle-servicio"
        tabIndex={-1}
        data-lenis-prevent
      >
        <button type="button" className="bento-dialog__close" onClick={onClose}>
          <X size={20} aria-hidden="true" />
          <span className="visually-hidden">Cerrar detalle</span>
        </button>
        <img src={image(service)} alt="" width={1344} height={768} />
        <div className="bento-dialog__body">
          <p className="eyebrow">{service.kicker}</p>
          <h3 id="detalle-servicio">{service.title}</h3>
          <p>{service.headline}</p>
          <dl className="bento-dialog__facts">
            {service.highlights.map((item) => (
              <div key={item.label}>
                <dt>{item.label}</dt>
                <dd>{item.value}</dd>
              </div>
            ))}
          </dl>
          <ul>
            {service.features.map((feature) => (
              <li key={feature.title}>
                <strong>{feature.title}.</strong> {feature.text}
              </li>
            ))}
          </ul>
          <Link to={`/servicios#${service.id}`} className="text-link">
            Ir a {service.title} <ArrowRight size={18} aria-hidden="true" />
          </Link>
        </div>
      </div>
    </div>
  );
}
