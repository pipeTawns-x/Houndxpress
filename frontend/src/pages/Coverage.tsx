import { Reveal } from "../components/motion/Reveal.tsx";
import { Globe, MapPin } from "lucide-react";
import { NetworkExplorer } from "../components/home/NetworkExplorer.tsx";
import { ButtonLink } from "../components/ui/ButtonLink.tsx";
import { PageHero } from "../components/ui/PageHero.tsx";
import { Section, SectionHeader } from "../components/ui/Section.tsx";
import { COUNTRIES, HUBS } from "../content/coverage.ts";
import { useDocumentTitle } from "../hooks/useDocumentTitle.ts";

export default function Coverage() {
  useDocumentTitle("Cobertura en Estados Unidos y Latinoamérica");
  return (
    <>
      <PageHero
        image="cobertura-frontera"
        layout="split"
        title="Una red que conecta Estados Unidos con toda Latinoamérica"
        description="Nuestras instalaciones en Miami son el centro operativo para los envíos a LATAM, y Laredo es nuestro centro de EE. UU. hacia México."
      />

      <Section tone="dark" aria-labelledby="titulo-mapa">
        <div className="section__stack">
          <SectionHeader
            id="titulo-mapa"
            tone="dark"
            title="Dos hubs en USA y diez puntos de entrada en LATAM"
            description="Combinamos tecnología y logística para facilitar envíos de comercio electrónico a cualquier destino. El mapa muestra diez de las ciudades de la red."
          />
          <NetworkExplorer />
        </div>
      </Section>

      <Section tone="surface" aria-labelledby="titulo-hubs">
        <div className="section__stack">
          <SectionHeader
            id="titulo-hubs"
            title="Hubs a lo largo de México y Estados Unidos"
            description="Múltiples puntos de entrada y salida del país, con almacenes para reducir costos y tiempos de traslado."
          />
          <ul className="card-grid">
            {HUBS.map((hub, index) => (
              <Reveal as="li" key={hub.id} index={index} className="hub-card">
                <span className="hub-card__icon-box">
                  <MapPin className="hub-card__icon" aria-hidden="true" />
                </span>
                <div className="hub-card__heading">
                  <h3 className="hub-card__title">{hub.name}</h3>
                  <p className="hub-card__region">{hub.region}</p>
                </div>
                <p className="hub-card__role">{hub.role}</p>
                <ul className="hub-card__details">
                  {hub.details.map((detail) => (
                    <li key={detail} className="hub-card__detail">
                      {detail}
                    </li>
                  ))}
                </ul>
              </Reveal>
            ))}
          </ul>
        </div>
      </Section>

      <Section aria-labelledby="titulo-paises">
        <div className="section__stack">
          <SectionHeader
            id="titulo-paises"
            title="Ampliamos nuestra presencia en América Latina"
            description="Operamos en Argentina, Brasil, Chile, Colombia y México."
          />
          <ul className="card-grid">
            {COUNTRIES.map((country, index) => (
              <Reveal
                as="li"
                key={country.name}
                index={index}
                className="country-card"
              >
                <div className="country-card__heading">
                  <Globe className="country-card__icon" aria-hidden="true" />
                  <h3 className="country-card__title">{country.name}</h3>
                </div>
                <p className="country-card__status">{country.status}</p>
                <p className="country-card__text">{country.text}</p>
              </Reveal>
            ))}
          </ul>
          <ButtonLink to="/contacto" size="lg" className="section__action">
            Habla con nuestro equipo
          </ButtonLink>
        </div>
      </Section>
    </>
  );
}
