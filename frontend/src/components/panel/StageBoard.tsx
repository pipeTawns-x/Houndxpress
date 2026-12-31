import { useRef, useState } from "react";
import { Link } from "react-router";
import { History } from "lucide-react";
import { NETWORK_NODES } from "../../content/coverage.ts";
import {
  LAST_STAGE,
  STAGES,
  formatGuideNumber,
  getStage,
  lastUpdate,
  nextStage,
} from "../../domain/index.ts";
import type { AdvanceInput, Guide, StageCode } from "../../domain/index.ts";
import { OrderNote } from "./OrderNote.tsx";
import { Button } from "../ui/Button.tsx";
import { Select } from "../ui/fields.tsx";

export interface StageBoardProps {
  guides: readonly Guide[];
  onAdvance: (number: string, input: AdvanceInput) => Promise<Guide>;
  onHistory?: (number: string) => void;
}

const DAY = 86_400_000;

function idleLabel(guide: Guide): string {
  if (guide.currentStatus === LAST_STAGE) return "Entregada";
  const days = Math.max(0, Math.floor((Date.now() - Date.parse(lastUpdate(guide))) / DAY));
  if (days === 0) return "Con movimiento hoy";
  return `${String(days)} ${days === 1 ? "día" : "días"} sin movimiento`;
}

/**
 * Tablero por etapas: una columna por etapa. Una guía solo avanza a la
 * siguiente, con el botón o arrastrándola; si el servidor lo rechaza, vuelve a
 * su columna y se explica.
 */
export function StageBoard({ guides, onAdvance, onHistory }: StageBoardProps) {
  const [location, setLocation] = useState("");
  // Destino de cada guía con un avance en curso: la tarjeta se ve ya en su nueva columna.
  const [moving, setMoving] = useState<ReadonlyMap<string, StageCode>>(() => new Map());
  const inFlight = useRef(new Set<string>());
  const dragged = useRef<Guide | null>(null);
  const [notice, setNotice] = useState<{ kind: "ok" | "error"; text: string } | null>(null);

  async function advance(guide: Guide) {
    const stage = nextStage(guide.currentStatus);
    const number = guide.trackingNumber;
    if (!stage || inFlight.current.has(number)) return;
    inFlight.current.add(number);
    setMoving((current) => new Map(current).set(number, stage));
    setNotice(null);
    try {
      await onAdvance(number, { stage, location });
      setNotice({
        kind: "ok",
        text: `La guía ${formatGuideNumber(number)} avanzó a “${getStage(stage).label}”.`,
      });
    } catch (error) {
      setNotice({
        kind: "error",
        text: `La guía ${formatGuideNumber(number)} regresó a su etapa. ${
          error instanceof Error ? error.message : "No se pudo avanzar."
        }`,
      });
    } finally {
      inFlight.current.delete(number);
      setMoving((current) => {
        const next = new Map(current);
        next.delete(number);
        return next;
      });
    }
  }

  function drop(stage: StageCode) {
    const guide = dragged.current;
    dragged.current = null;
    if (!guide || guide.currentStatus === stage) return;
    if (nextStage(guide.currentStatus) !== stage) {
      setNotice({ kind: "error", text: "Solo puede avanzar a la etapa siguiente." });
      return;
    }
    void advance(guide);
  }

  const stageOf = (guide: Guide) => moving.get(guide.trackingNumber) ?? guide.currentStatus;

  return (
    <div className="stage-board">
      <div className="stage-board__tools">
        <Select
          label="Ubicación del avance"
          required={false}
          hint="Se anota en el historial de cada guía que avances."
          value={location}
          onChange={(event) => {
            setLocation(event.target.value);
          }}
        >
          <option value="">Sin ubicación</option>
          {NETWORK_NODES.map(({ name }) => (
            <option key={name} value={name}>
              {name}
            </option>
          ))}
        </Select>
        <div role="status" aria-live="polite">
          {notice?.kind === "ok" ? <p className="notice notice--success">{notice.text}</p> : null}
        </div>
        {notice?.kind === "error" ? (
          <p role="alert" className="notice notice--danger">
            {notice.text}
          </p>
        ) : null}
      </div>
      <div className="stage-board__columns" tabIndex={0} role="group" aria-label="Tablero por etapas">
        {STAGES.map((stage) => {
          const cards = guides.filter((guide) => stageOf(guide) === stage.code);
          const titleId = `columna-${stage.code}`;
          return (
            <section key={stage.code} className="stage-board__column" aria-labelledby={titleId}>
              <h3 id={titleId}>
                <span aria-hidden="true">{stage.order}</span> {stage.label}
                <strong>{cards.length}</strong>
              </h3>
              <ul
                aria-label={`${stage.label}: ${String(cards.length)}`}
                onDragOver={(event) => {
                  event.preventDefault();
                }}
                onDrop={(event) => {
                  event.preventDefault();
                  drop(stage.code);
                }}
              >
                {cards.map((guide) => {
                  const next = nextStage(stageOf(guide));
                  const busy = moving.has(guide.trackingNumber);
                  const number = formatGuideNumber(guide.trackingNumber);
                  return (
                    <li
                      key={guide.trackingNumber}
                      className="stage-board__card"
                      draggable={!busy && guide.currentStatus !== LAST_STAGE}
                      aria-busy={busy || undefined}
                      onDragStart={(event) => {
                        dragged.current = guide;
                        event.dataTransfer?.setData("text/plain", guide.trackingNumber);
                      }}
                    >
                      <Link to={`/panel/guias/${guide.trackingNumber}`} draggable={false}>
                        {number}
                      </Link>
                      <p>{guide.destination}</p>
                      <OrderNote guide={guide} />
                      <p className="stage-board__idle">{idleLabel(guide)}</p>
                      <div className="stage-board__actions">
                        {next ? (
                          <Button
                            loading={busy}
                            onClick={() => {
                              void advance(guide);
                            }}
                          >
                            Avanzar a {getStage(next).shortLabel}
                            <span className="visually-hidden"> (guía {number})</span>
                          </Button>
                        ) : null}
                        {onHistory ? (
                          <Button
                            variant="ghost"
                            size="icon"
                            aria-label={`Historial de la guía ${number}`}
                            onClick={() => {
                              onHistory(guide.trackingNumber);
                            }}
                          >
                            <History size={18} aria-hidden="true" />
                          </Button>
                        ) : null}
                      </div>
                    </li>
                  );
                })}
              </ul>
              {cards.length === 0 ? <p className="stage-board__empty">Sin guías aquí.</p> : null}
            </section>
          );
        })}
      </div>
    </div>
  );
}
