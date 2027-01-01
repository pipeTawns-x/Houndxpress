import { useEffect, useRef, useState } from "react";
import type { KeyboardEvent, ReactNode } from "react";
import { Pause, Play } from "lucide-react";
import { SCENES } from "../../content/scenes.ts";
import { useMediaQuery } from "../../hooks/useMediaQuery.ts";
import { HeroMedia } from "../motion/HeroMedia.tsx";
import { bem } from "../../lib/bem.ts";

const media = (name: string) => `/media/${name}.webp`;

/**
 * Portada a sangre completa: una escena por servicio, con una sola transición,
 * barra de progreso, miniaturas y pausa. No avanza sola con movimiento
 * reducido, fuera de pantalla ni después de elegir una escena a mano.
 */
export function HeroScenes({ children }: { children?: ReactNode }) {
  const reduced = useMediaQuery("(prefers-reduced-motion: reduce)");
  const [{ index, previous }, setScene] = useState<{
    index: number;
    previous: number | null;
  }>({
    index: 0,
    previous: null,
  });
  const [paused, setPaused] = useState(false);
  const [visible, setVisible] = useState(true);
  const root = useRef<HTMLElement>(null);
  const progress = useRef<HTMLSpanElement>(null);
  const thumbs = useRef<(HTMLButtonElement | null)[]>([]);
  const playing = !paused && !reduced && visible;

  const show = (next: number) => {
    setScene((current) =>
      current.index === next
        ? current
        : { index: next, previous: current.index },
    );
  };

  useEffect(() => {
    const element = root.current;
    if (!element || typeof IntersectionObserver !== "function") return;
    const observer = new IntersectionObserver((entries) => {
      setVisible(entries.at(-1)?.isIntersecting ?? true);
    });
    observer.observe(element);
    return () => {
      observer.disconnect();
    };
  }, []);

  useEffect(() => {
    const bar = progress.current;
    if (!bar || !playing) return;
    const advance = () => {
      show((index + 1) % SCENES.length);
    };
    bar.addEventListener("animationend", advance);
    return () => {
      bar.removeEventListener("animationend", advance);
    };
  }, [index, playing]);

  function choose(next: number) {
    setPaused(true);
    show(next);
  }

  function onKeyDown(event: KeyboardEvent) {
    const step =
      event.key === "ArrowRight" ? 1 : event.key === "ArrowLeft" ? -1 : 0;
    if (step === 0) return;
    event.preventDefault();
    const next = (index + step + SCENES.length) % SCENES.length;
    choose(next);
    thumbs.current[next]?.focus();
  }

  const wanted = new Set([index, previous, (index + 1) % SCENES.length]);
  const current = SCENES[index];

  return (
    <section
      ref={root}
      className="scenes"
      aria-label="Escenas de servicio"
      data-playing={playing}
    >
      <HeroMedia hero={root} className="scenes__media">
        {SCENES.map((item, position) => (
          <div
            key={item.image}
            className={bem("scenes__slide", {
              active: position === index,
              previous: position === previous,
              entering: position === index && previous !== null,
            })}
          >
            {wanted.has(position) ? (
              <img
                src={media(item.image)}
                srcSet={`${media(`${item.image}-720`)} 720w, ${media(item.image)} 1344w`}
                sizes="(max-width: 767px) 220vw, 100vw"
                alt=""
                width={1344}
                height={768}
                fetchPriority={position === 0 ? "high" : "low"}
              />
            ) : null}
          </div>
        ))}
      </HeroMedia>
      <div className="container scenes__inner">
        {children}
        <div className="scenes__switcher">
          <p className="scenes__caption">
            <strong>{current?.title}</strong>
            <span>{current?.summary}</span>
          </p>
          <div className="scenes__controls">
            <span className="scenes__count">
              {index + 1} de {SCENES.length}
            </span>
            {reduced ? null : (
              <button
                type="button"
                className="scenes__toggle"
                aria-label={paused ? "Reanudar escenas" : "Pausar escenas"}
                onClick={() => {
                  setPaused(!paused);
                }}
              >
                {paused ? (
                  <Play size={16} aria-hidden="true" />
                ) : (
                  <Pause size={16} aria-hidden="true" />
                )}
              </button>
            )}
          </div>
          <div
            className="scenes__thumbs"
            role="group"
            aria-label="Elegir escena"
            onKeyDown={onKeyDown}
          >
            {SCENES.map((item, position) => (
              <button
                key={item.image}
                ref={(element) => {
                  thumbs.current[position] = element;
                }}
                type="button"
                className="scenes__thumb"
                aria-label={`Escena ${String(position + 1)}: ${item.title}`}
                aria-pressed={position === index}
                onClick={() => {
                  choose(position);
                }}
              >
                <img
                  src={media(`${item.image}-720`)}
                  alt=""
                  width={720}
                  height={411}
                />
                <span>{item.title}</span>
                {position === index ? (
                  <span
                    ref={progress}
                    className="scenes__progress"
                    data-testid="scene-progress"
                  />
                ) : null}
              </button>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
