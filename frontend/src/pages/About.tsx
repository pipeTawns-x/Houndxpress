import { Reveal } from "../components/motion/Reveal.tsx";
import { useState } from "react";
import { PageHero } from "../components/ui/PageHero.tsx";
import { Section, SectionHeader } from "../components/ui/Section.tsx";
import { AXES } from "../content/culture.ts";
import { STATS } from "../content/site.ts";
import { useDocumentTitle } from "../hooks/useDocumentTitle.ts";

export default function About() {
  useDocumentTitle("Nosotros");
  return (
    <>
      <PageHero
        image="nosotros-operacion"
        layout="center"
        title="Impulsamos el crecimiento del ecommerce sin fronteras"
        description="Soluciones logísticas integrales y comercio internacional, diseñadas para conectar negocios con el mundo."
      >
        <dl className="page-hero__facts">
          {STATS.map((stat) => (
            <div key={stat.label}>
              <dt>{stat.label}</dt>
              <dd>{stat.value}</dd>
            </div>
          ))}
        </dl>
      </PageHero>

      <Section aria-labelledby="titulo-filosofia">
        <div className="philosophy">
          <SectionHeader
            id="titulo-filosofia"
            title="Tecnología, aduanas y comercio exterior en un solo socio"
            description="Nuestra experiencia nos posiciona como un socio estratégico de referencia en servicios de ecommerce cross border, para empresas nacionales e internacionales que buscan crecer sin fronteras."
          />
          <Reveal className="philosophy__text">
            <p>
              Incorporamos tecnología propia que da acceso inmediato a la
              información y garantiza una operación ágil, transparente y
              eficiente.
            </p>
            <p>
              Contamos con un equipo altamente calificado, con profundo
              conocimiento en logística, aduanas y comercio exterior. Operamos
              en las principales aduanas de Estados Unidos y América Latina.
            </p>
            <p>
              Nuestra prioridad es generar valor sostenible para todos nuestros
              grupos de interés, promoviendo el crecimiento, la rentabilidad y
              la responsabilidad social, con un compromiso permanente con la
              innovación y el cuidado del medio ambiente.
            </p>
          </Reveal>
        </div>
      </Section>

      <Section tone="surface" aria-labelledby="titulo-ejes">
        <div className="section__stack">
          <SectionHeader
            id="titulo-ejes"
            title="Los seis ejes de nuestra cultura"
            description="Son la base de cómo pensamos, actuamos y servimos, y reflejan nuestro compromiso con clientes, colaboradores y entorno."
          />
          <CultureAxes />
        </div>
      </Section>
    </>
  );
}

/** Los seis ejes como selector: se elige uno y se lee a tamaño grande. */
function CultureAxes() {
  const [selected, setSelected] = useState(0);
  const axis = AXES[selected];
  return (
    <div className="axes">
      <ul className="axes__list">
        {AXES.map((item, index) => (
          <li key={item.title}>
            <button
              type="button"
              aria-pressed={index === selected}
              onClick={() => {
                setSelected(index);
              }}
            >
              <item.icon size={20} aria-hidden="true" />
              {item.title}
            </button>
          </li>
        ))}
      </ul>
      {axis ? (
        <div className="axes__panel" aria-live="polite" key={axis.title}>
          <axis.icon size={48} aria-hidden="true" />
          <h3>{axis.title}</h3>
          <p>{axis.text}</p>
        </div>
      ) : null}
    </div>
  );
}
