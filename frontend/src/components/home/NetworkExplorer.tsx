import { useState } from "react";
import { NETWORK_NODES } from "../../content/coverage.ts";
import { NetworkMap } from "../illustrations/NetworkMap.tsx";

/** La red de rutas como pieza visual: cada ciudad resalta sus conexiones. */
export function NetworkExplorer() {
  const [active, setActive] = useState<string | null>(null);
  const node = NETWORK_NODES.find((item) => item.id === active);
  return (
    <div className="network-explorer">
      <NetworkMap className="network-explorer__map" activeId={active} />
      <div className="network-explorer__panel">
        <ul className="network-explorer__cities" aria-label="Ciudades de la red">
          {NETWORK_NODES.map((item) => (
            <li key={item.id}>
              <button
                type="button"
                aria-pressed={item.id === active}
                onPointerEnter={() => {
                  setActive(item.id);
                }}
                onFocus={() => {
                  setActive(item.id);
                }}
                onClick={() => {
                  setActive(item.id);
                }}
              >
                {item.name.split(",")[0]}
              </button>
            </li>
          ))}
        </ul>
        <p className="network-explorer__role" role="status">
          {node ? `${node.name}: ${node.role}.` : "Elige una ciudad para ver sus rutas."}
        </p>
      </div>
    </div>
  );
}
