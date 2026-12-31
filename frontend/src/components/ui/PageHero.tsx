import type { ReactNode } from "react";
import { bem } from "../../lib/bem.ts";
import { Container } from "./Section.tsx";

interface PageHeroProps {
  /** Archivo en `/media`, sin extensión. Cada página tiene el suyo. */
  image: string;
  /** Composición: texto abajo a la izquierda, centrado, o texto con la imagen a un lado. */
  layout: "base" | "center" | "split";
  eyebrow?: string;
  title: string;
  description: ReactNode;
  children?: ReactNode;
}

/** Portada de una página interior: imagen propia, título y, debajo, su interacción. */
export function PageHero({ image, layout, eyebrow, title, description, children }: PageHeroProps) {
  return (
    <div className={bem("page-hero", layout)}>
      <div className="page-hero__media" aria-hidden="true">
        <img src={`/media/${image}.webp`} alt="" width={1344} height={768} fetchPriority="high" />
      </div>
      <Container className="page-hero__inner">
        <div className="page-hero__copy">
          {eyebrow ? <p className="eyebrow eyebrow--dark">{eyebrow}</p> : null}
          <h1>{title}</h1>
          <p className="page-hero__lead">{description}</p>
        </div>
        {children}
      </Container>
    </div>
  );
}
