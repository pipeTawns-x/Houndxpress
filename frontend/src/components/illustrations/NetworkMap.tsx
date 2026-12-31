import { useId } from "react";
import { LAND_OUTLINES } from "../../content/land.ts";
import { NETWORK_NODES, NETWORK_ROUTES } from "../../content/coverage.ts";
import { bem, cx } from "../../lib/bem.ts";
import { MAP_HEIGHT as HEIGHT, MAP_WIDTH as WIDTH, arcPath, project } from "../../lib/projection.ts";

/**
 * Mapa de la red: retícula de puntos y nodos en las coordenadas reales de cada
 * ciudad (proyección equirrectangular) unidos por arcos desde Miami y Laredo.
 * Las etiquetas SVG comparten la proyección y la lista accesible enumera las ciudades.
 */
const LAND = LAND_OUTLINES.map((outline) =>
  outline
    .map(([lon, lat], index) => {
      const { x, y } = project(lat, lon);
      return `${index === 0 ? "M" : "L"} ${x.toFixed(1)} ${y.toFixed(1)}`;
    })
    .join(" ")
    .concat(" Z"),
).join(" ");

export function NetworkMap({ className, activeId = null }: { className?: string; activeId?: string | null }) {
  const uid = useId();
  const dotsId = `${uid}-dots`;
  const titleId = `${uid}-title`;
  const descId = `${uid}-desc`;
  const points = new Map(NETWORK_NODES.map((node) => [node.id, project(node.lat, node.lon)]));

  return (
    <figure className={cx("network-map", className)}>
      <div className="network-map__stage">
        <svg
          viewBox={`0 0 ${String(WIDTH)} ${String(HEIGHT)}`}
          role="img"
          aria-labelledby={titleId}
          aria-describedby={descId}
          className="network-map__svg"
        >
          <title id={titleId}>Mapa de la red de Hound Express</title>
          <desc id={descId}>
            Diez de las ciudades de la red, unidas por rutas: los hubs de Laredo y Miami, cuatro ciudades de México y cuatro de
            Sudamérica.
          </desc>
          <defs>
            <pattern id={dotsId} width="12" height="12" patternUnits="userSpaceOnUse">
              <circle cx="6" cy="6" r="1.9" className="network-map__dot" />
            </pattern>
            <radialGradient id={`${uid}-glow`} cx="30%" cy="20%" r="70%">
              <stop offset="0" stopColor="#4cbed8" stopOpacity="0.16" />
              <stop offset="1" stopColor="#4cbed8" stopOpacity="0" />
            </radialGradient>
          </defs>
          <path d={LAND} className="network-map__land" />
          <path d={LAND} fill={`url(#${dotsId})`} />
          <rect width={WIDTH} height={HEIGHT} fill={`url(#${uid}-glow)`} />

          <g fill="none" strokeLinecap="round" className="network-map__routes">
            {NETWORK_ROUTES.map(([fromId, toId]) => {
              const from = points.get(fromId);
              const to = points.get(toId);
              if (!from || !to) return null;
              return (
                <path
                  key={`${fromId}-${toId}`}
                  d={arcPath(from, to)}
                  className={bem("network-map__route", { active: fromId === activeId || toId === activeId })}
                  strokeWidth="2.5"
                  strokeDasharray="6 6"
                />
              );
            })}
          </g>

          {NETWORK_NODES.map((node) => {
            const point = points.get(node.id);
            if (!point) return null;
            const radius = node.primary ? 9 : 6;
            return (
              <g key={node.id}>
                {node.primary ? (
                  <circle cx={point.x} cy={point.y} r={radius + 8} className="network-map__node-halo" />
                ) : null}
                <circle
                  cx={point.x}
                  cy={point.y}
                  r={radius}
                  className={bem("network-map__node", { latam: node.kind === "latam", active: node.id === activeId })}
                  strokeWidth={node.kind === "latam" ? 3 : 2.5}
                />
              </g>
            );
          })}
          {NETWORK_NODES.map((node) => {
            const point = points.get(node.id);
            if (!point || node.label === null) return null;
            const left = node.side === "left";
            const right = node.side === "right";
            return (
              <text
                key={`label-${node.id}`}
                x={point.x}
                y={point.y}
                dx={left ? -12 : right ? 12 : 0}
                dy={node.side === "top" ? -20 : 4}
                textAnchor={left ? "end" : right ? "start" : "middle"}
                aria-hidden="true"
                className={bem("network-map__city", { minor: node.minor })}
              >
                {node.label}
              </text>
            );
          })}
        </svg>
      </div>

      <figcaption className="network-map__caption">
        Ciudades de la red de Hound Express:
        <ul>
          {NETWORK_NODES.map((node) => (
            <li key={node.id}>
              {node.name}: {node.role}.
            </li>
          ))}
        </ul>
      </figcaption>
    </figure>
  );
}
