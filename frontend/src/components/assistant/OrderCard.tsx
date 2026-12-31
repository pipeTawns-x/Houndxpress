import type { OrderCardData } from "../../services/assistant.ts";
import { formatGuideNumber, getStage, STAGES } from "../../domain/index.ts";
import { bem } from "../../lib/bem.ts";
import { minutesSince, sinceLabel } from "./since.ts";

/** Una lectura de más de una hora ya no se muestra. */
const FRESH_MINUTES = 60;

/** Avance de una guía en las cinco etapas. */
export function StageProgress({ code }: { code: OrderCardData["currentStatus"] }) {
  const stage = getStage(code);
  return (
    <div
      className="stage-progress"
      role="img"
      aria-label={`Etapa ${String(stage.order)} de ${String(STAGES.length)}: ${stage.label}`}
    >
      {STAGES.map((item) => (
        <span key={item.code} className={item.order <= stage.order ? "is-done" : undefined} />
      ))}
    </div>
  );
}

export function OrderCard({ card }: { card: OrderCardData }) {
  const read = card.readAt === null ? null : minutesSince(card.readAt);
  return (
    <article className={bem("order-card", { stalled: card.stalled })}>
      <p className="order-card__description">{card.description}</p>
      <p className="order-card__number">{formatGuideNumber(card.trackingNumber)}</p>
      <StageProgress code={card.currentStatus} />
      <p className="order-card__stage">{getStage(card.currentStatus).label}</p>
      <dl className="order-card__facts">
        <div>
          <dt>Destino</dt>
          <dd>{card.destination}</dd>
        </div>
        <div>
          <dt>Última ubicación</dt>
          <dd>{card.lastLocation}</dd>
        </div>
      </dl>
      {card.stalled ? (
        <p className="order-card__stalled">
          Sin movimiento desde hace {card.daysWithoutMovement} {card.daysWithoutMovement === 1 ? "día" : "días"}.
        </p>
      ) : null}
      {read !== null && read <= FRESH_MINUTES ? (
        <p className="order-card__read">Estado {sinceLabel(read)}.</p>
      ) : null}
    </article>
  );
}
