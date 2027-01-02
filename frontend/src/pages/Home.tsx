import { Link, useNavigate } from "react-router";
import { ArrowUpRight } from "lucide-react";
import { HeroScenes } from "../components/home/HeroScenes.tsx";
import { NetworkExplorer } from "../components/home/NetworkExplorer.tsx";
import { ServiceBento } from "../components/home/ServiceBento.tsx";
import { StoryJourney } from "../components/home/StoryJourney.tsx";
import { Drift } from "../components/motion/Drift.tsx";
import { Magnetic } from "../components/motion/Magnetic.tsx";
import { Reveal } from "../components/motion/Reveal.tsx";
import { ScrollWords } from "../components/motion/ScrollWords.tsx";
import { TrackingSearch } from "../components/tracking/TrackingSearch.tsx";
import { Accordion, AccordionItem } from "../components/ui/Accordion.tsx";
import { FaqAnswer } from "../components/ui/FaqAnswer.tsx";
import { ButtonLink } from "../components/ui/ButtonLink.tsx";
import { FAQ, FEATURED_FAQ_IDS } from "../content/faq.ts";
import { useDocumentTitle } from "../hooks/useDocumentTitle.ts";
import { trackingPath } from "../lib/routes.ts";

export default function Home() {
  useDocumentTitle("Logística cross-border para ecommerce");
  const navigate = useNavigate();
  return (
    <>
      <HeroScenes>
        <div className="scenes__lead">
          <p className="scenes__kicker">Estados Unidos ↔ Latinoamérica</p>
          <h1 aria-label="Movemos tu ecommerce de local a global.">
            <span>Movemos tu ecommerce</span>
            <span>
              de local a <em>global.</em>
            </span>
          </h1>
          <div className="scenes__tracking">
            <TrackingSearch
              onSearch={(numbers) => {
                void navigate(trackingPath(numbers));
              }}
            />
            <p>Tu número está en el correo de tu compra.</p>
          </div>
        </div>
      </HeroScenes>
      <StoryJourney />
      <section className="network-section" aria-labelledby="titulo-cobertura">
        <div className="container">
          <div className="network-section__heading">
            <ScrollWords
              id="titulo-cobertura"
              text="Conectamos Estados Unidos y Latinoamérica."
            />
            <p>
              Miami conecta con LATAM. Laredo conecta con México. Una red
              diseñada para tu ecommerce.
            </p>
            <ButtonLink to="/cobertura" variant="secondary" tone="dark">
              Explorar cobertura <ArrowUpRight size={18} aria-hidden="true" />
            </ButtonLink>
          </div>
          <NetworkExplorer />
        </div>
      </section>
      <ServiceBento />
      <section className="freight-about" aria-labelledby="titulo-nosotros">
        <div className="container freight-about__layout">
          <div className="freight-about__image">
            <Drift>
              <img
                src="/media/inicio-nosotros.webp"
                width={1344}
                height={768}
                loading="lazy"
                alt="Vista ilustrativa de coordinadores frente a un patio de camiones"
              />
            </Drift>
          </div>
          <Reveal className="freight-about__copy">
            <h2 id="titulo-nosotros">
              Detrás de cada envío,
              <br />
              hay una operación
              <br />
              que lo hace posible.
            </h2>
            <p>
              Tecnología, aduanas y comercio exterior en un solo socio.
              Soluciones logísticas que conectan negocios con el mundo.
            </p>
            <ButtonLink to="/nosotros" variant="secondary" tone="dark">
              Conoce Hound Express <ArrowUpRight size={18} aria-hidden="true" />
            </ButtonLink>
          </Reveal>
        </div>
      </section>
      <section
        className="freight-support container"
        aria-labelledby="titulo-preguntas"
      >
        <div>
          <h2 id="titulo-preguntas">
            Tu envío.
            <br />
            Tus preguntas.
          </h2>
          <Link to="/preguntas" className="text-link">
            Ver todas las preguntas
          </Link>
        </div>
        <Accordion>
          {FEATURED_FAQ_IDS.flatMap(
            (id) => FAQ.find((entry) => entry.id === id) ?? [],
          ).map((entry) => (
            <AccordionItem key={entry.id} question={entry.question}>
              <FaqAnswer entry={entry} />
            </AccordionItem>
          ))}
        </Accordion>
      </section>
      <section
        className="freight-contact container"
        aria-labelledby="titulo-contacto"
      >
        <div>
          <h2 id="titulo-contacto">
            Tu negocio no termina
            <br />
            en la frontera.
          </h2>
        </div>
        <Magnetic>
          <ButtonLink to="/contacto" size="lg">
            Contactar al equipo <ArrowUpRight aria-hidden="true" />
          </ButtonLink>
        </Magnetic>
      </section>
    </>
  );
}
