import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router";
import { MessageCircle } from "lucide-react";
import { useAssistant } from "../components/assistant/assistantContext.ts";
import { StageProgress } from "../components/assistant/OrderCard.tsx";
import { Button } from "../components/ui/Button.tsx";
import { PageHero } from "../components/ui/PageHero.tsx";
import { Container } from "../components/ui/Section.tsx";
import { formatGuideNumber, getStage } from "../domain/index.ts";
import { useDocumentTitle } from "../hooks/useDocumentTitle.ts";
import { authClient } from "../services/auth.ts";
import { RepositoryError } from "../services/guideRepository.ts";
import { myGuidesClient } from "../services/myGuides.ts";
import type { MyGuide } from "../services/myGuides.ts";
import { onSessionChanged } from "../services/sessionEvents.ts";

type State = { kind: "loading" } | { kind: "ready"; guides: MyGuide[] } | { kind: "error"; message: string };

export default function MyShipments() {
  useDocumentTitle("Mis envíos");
  const navigate = useNavigate();
  const { openAssistant } = useAssistant();
  const [state, setState] = useState<State>({ kind: "loading" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let active = true;
    void myGuidesClient.list().then(
      (guides) => {
        if (active) setState({ kind: "ready", guides });
      },
      (error: unknown) => {
        if (!active) return;
        if (error instanceof RepositoryError && (error.status === 401 || error.status === 403)) {
          void navigate("/acceso", { replace: true, state: { from: "/mis-envios" } });
          return;
        }
        setState({
          kind: "error",
          message: error instanceof Error ? error.message : "No pudimos cargar tus envíos.",
        });
      },
    );
    return () => {
      active = false;
    };
  }, [attempt, navigate]);

  // Los envíos en pantalla son de quien entró antes: se quitan antes de volver a pedirlos.
  useEffect(
    () =>
      onSessionChanged(() => {
        setState({ kind: "loading" });
        setAttempt((value) => value + 1);
      }),
    [],
  );

  const signOut = useCallback(async () => {
    try {
      await authClient.logout();
      await navigate("/acceso", { replace: true });
    } catch (error) {
      setState({ kind: "error", message: error instanceof Error ? error.message : "No pudimos cerrar la sesión." });
    }
  }, [navigate]);

  return (
    <>
      <PageHero
        image="mis-envios"
        layout="base"
        title="Mis envíos"
        description="El avance de tus guías en las cinco etapas, y un asistente que responde sobre ellas."
      />
      <Container className="shipments">
        {state.kind === "loading" ? (
          <p role="status" className="loading-state">
            Cargando tus envíos…
          </p>
        ) : null}
        {state.kind === "error" ? (
          <div role="alert" className="error-panel">
            <p>{state.message}</p>
            <Button
              variant="secondary"
              onClick={() => {
                setState({ kind: "loading" });
                setAttempt((value) => value + 1);
              }}
            >
              Reintentar
            </Button>
          </div>
        ) : null}
        {state.kind === "ready" ? (
          <>
            <div className="shipments__bar">
              <p>
                {state.guides.length === 1 ? "1 envío" : `${String(state.guides.length)} envíos`} en tu cuenta.
              </p>
              <Button variant="ghost" onClick={() => void signOut()}>
                Cerrar sesión
              </Button>
            </div>
            {state.guides.length === 0 ? (
              <div className="empty-state">
                <p className="empty-state__text">Todavía no tienes envíos en tu cuenta.</p>
                <Link to="/rastreo" className="text-link">
                  Rastrear con un número de guía
                </Link>
              </div>
            ) : (
              <ul className="shipments__list">
                {state.guides.map((guide) => (
                  <li key={guide.trackingNumber} className="shipment">
                    <div className="shipment__head">
                      <h2>{guide.description}</h2>
                      <p>{formatGuideNumber(guide.trackingNumber)}</p>
                    </div>
                    <StageProgress code={guide.currentStatus} />
                    <p className="shipment__stage">{getStage(guide.currentStatus).label}</p>
                    <p>
                      {guide.origin} → {guide.destination}. Último registro en {guide.lastLocation}.
                    </p>
                    {guide.stalled ? (
                      <p className="order-card__stalled">
                        Sin movimiento desde hace {guide.daysWithoutMovement} días.
                      </p>
                    ) : null}
                    <Button
                      variant="secondary"
                      onClick={() => {
                        openAssistant(`¿Qué pasó con mi pedido ${formatGuideNumber(guide.trackingNumber)}?`);
                      }}
                    >
                      <MessageCircle size={18} aria-hidden="true" /> Hablar con el asistente
                    </Button>
                  </li>
                ))}
              </ul>
            )}
          </>
        ) : null}
      </Container>
    </>
  );
}
