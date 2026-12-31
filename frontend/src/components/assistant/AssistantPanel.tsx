import { useEffect, useRef } from "react";
import { Link } from "react-router";
import { ArrowUp, Trash2, X } from "lucide-react";
import type { BorderWait, Turn } from "../../services/assistant.ts";
import { useModalBehavior } from "../../hooks/useModalBehavior.ts";
import { useScrollLock } from "../../hooks/useScrollLock.ts";
import { bem } from "../../lib/bem.ts";
import { Button } from "../ui/Button.tsx";
import { OrderCard } from "./OrderCard.tsx";
import { minutesSince, sinceLabel } from "./since.ts";

export interface Conversation {
  status: "checking" | "signed-out" | "unavailable" | "ready";
  turns: Turn[];
  pending: boolean;
  failure: { message: string; text: string } | null;
}

const SUGGESTIONS = ["¿Qué pasó con mi pedido?", "¿Dónde está mi paquete?", "¿Tengo algún envío detenido?"];
const MAX_MESSAGE = 500;

function Crossing({ wait }: { wait: BorderWait }) {
  const read = minutesSince(wait.readAt);
  return (
    <p className="assistant__crossing">
      Cruce {wait.port} · {wait.crossing} ({wait.lane === "fast" ? "carril rápido" : "carril estándar"}):{" "}
      {wait.minutes} min de espera. Fuente: CBP
      {read === null ? "" : `, ${sinceLabel(read)}`}.
    </p>
  );
}

interface Props {
  conversation: Conversation;
  draft: string;
  onDraft: (value: string) => void;
  onSend: (text: string, retry?: boolean) => void;
  onClear: () => void;
  onReload: () => void;
  onClose: () => void;
}

/** Hoja lateral del asistente; en móvil ocupa toda la pantalla. */
export function AssistantPanel({ conversation, draft, onDraft, onSend, onClear, onReload, onClose }: Props) {
  const ref = useRef<HTMLDivElement>(null);
  const end = useRef<HTMLDivElement>(null);
  useModalBehavior(ref, onClose);
  useScrollLock(true);
  const { status, turns, pending, failure } = conversation;

  useEffect(() => {
    end.current?.scrollIntoView?.({ block: "end" });
  }, [turns.length, pending, failure]);

  function submit(text: string) {
    const value = text.trim();
    if (value && !pending) onSend(value);
  }

  return (
    <div className="assistant">
      <div className="assistant__backdrop" onClick={onClose} aria-hidden="true" />
      <div
        ref={ref}
        className="assistant__sheet"
        role="dialog"
        aria-modal="true"
        aria-labelledby="titulo-asistente"
        tabIndex={-1}
        data-lenis-prevent
      >
        <div className="assistant__header">
          <div>
            <h2 id="titulo-asistente">Asistente de pedidos</h2>
            <p>Solo consulta los envíos de tu cuenta.</p>
          </div>
          {status === "ready" && turns.length > 0 ? (
            <button type="button" className="assistant__icon" onClick={onClear} aria-label="Borrar conversación">
              <Trash2 size={18} aria-hidden="true" />
            </button>
          ) : null}
          <button type="button" className="assistant__icon" onClick={onClose} aria-label="Cerrar asistente">
            <X size={20} aria-hidden="true" />
          </button>
        </div>

        <div className="assistant__body">
          {status === "checking" ? <p role="status">Comprobando tu sesión…</p> : null}

          {status === "signed-out" ? (
            <div className="assistant__gate">
              <p>Inicia sesión para preguntar por tus pedidos. Con tu número de guía puedes rastrear sin cuenta.</p>
              <Link to="/acceso" className="button button--primary button--lg" onClick={onClose}>
                Iniciar sesión
              </Link>
              <Link to="/rastreo" className="text-link" onClick={onClose}>
                Rastrear sin sesión
              </Link>
            </div>
          ) : null}

          {status === "unavailable" ? (
            <div role="alert" className="assistant__failure">
              <p>{failure?.message}</p>
              <Button variant="secondary" onClick={onReload}>
                Reintentar
              </Button>
            </div>
          ) : null}

          {status === "ready" ? (
            <>
              {turns.length === 0 && !pending ? (
                <div className="assistant__suggestions">
                  <p>Pregunta por un envío o elige una de estas:</p>
                  {SUGGESTIONS.map((suggestion) => (
                    <button
                      key={suggestion}
                      type="button"
                      onClick={() => {
                        submit(suggestion);
                      }}
                    >
                      {suggestion}
                    </button>
                  ))}
                </div>
              ) : null}
              {/* Texto plano siempre: nada de la respuesta se interpreta como HTML ni como enlace. */}
              <div role="log" aria-live="polite" aria-label="Conversación" className="assistant__log">
                {turns.map((turn, index) => (
                  <div key={index} className={bem("assistant__turn", turn.role)}>
                    <span className="visually-hidden">{turn.role === "customer" ? "Tú:" : "Asistente:"}</span>
                    <p className="assistant__text">{turn.text}</p>
                    {turn.guides.map((card) => (
                      <OrderCard key={card.trackingNumber} card={card} />
                    ))}
                    {turn.borderWait ? <Crossing wait={turn.borderWait} /> : null}
                    {turn.notice ? <p className="assistant__notice">{turn.notice}</p> : null}
                  </div>
                ))}
              </div>
              {pending ? (
                <p role="status" className="assistant__pending">
                  Consultando tus pedidos…
                  <span> La primera respuesta puede tardar hasta medio minuto.</span>
                </p>
              ) : null}
              {failure ? (
                <div role="alert" className="assistant__failure">
                  <p>{failure.message}</p>
                  {failure.text ? (
                    <Button
                      variant="secondary"
                      onClick={() => {
                        onSend(failure.text, true);
                      }}
                    >
                      Reintentar
                    </Button>
                  ) : null}
                </div>
              ) : null}
              <div ref={end} />
            </>
          ) : null}
        </div>

        {status === "ready" ? (
          <form
            className="assistant__composer"
            onSubmit={(event) => {
              event.preventDefault();
              submit(draft);
            }}
          >
            <label className="visually-hidden" htmlFor="mensaje-asistente">
              Tu pregunta
            </label>
            <textarea
              id="mensaje-asistente"
              rows={2}
              maxLength={MAX_MESSAGE}
              value={draft}
              placeholder="Escribe tu pregunta"
              onChange={(event) => {
                onDraft(event.target.value);
              }}
              onKeyDown={(event) => {
                if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
                  event.preventDefault();
                  submit(draft);
                }
              }}
            />
            <button type="submit" disabled={pending || !draft.trim()} aria-label="Enviar">
              <ArrowUp size={20} aria-hidden="true" />
            </button>
          </form>
        ) : null}
      </div>
    </div>
  );
}
