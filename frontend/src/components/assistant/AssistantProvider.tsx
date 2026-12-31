import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { ReactNode } from "react";
import { authClient } from "../../services/auth.ts";
import { assistantClient } from "../../services/assistant.ts";
import type { Turn } from "../../services/assistant.ts";
import { RepositoryError } from "../../services/guideRepository.ts";
import { onSessionChanged, onSessionLost } from "../../services/sessionEvents.ts";
import { AssistantContext } from "./assistantContext.ts";
import { AssistantPanel } from "./AssistantPanel.tsx";
import type { Conversation } from "./AssistantPanel.tsx";

const EMPTY: Conversation = { status: "checking", turns: [], pending: false, failure: null };

const message = (error: unknown) =>
  error instanceof Error ? error.message : "No pudimos completar la operación.";

const signedOut = (error: unknown) =>
  error instanceof RepositoryError && (error.status === 401 || error.status === 403);

/**
 * Asistente de pedidos. La conversación vive solo en memoria y se descarta al
 * cambiar o perder la sesión; las respuestas en vuelo de la cuenta anterior se
 * ignoran.
 */
export function AssistantProvider({ children }: { children?: ReactNode }) {
  const [open, setOpen] = useState(false);
  const [draft, setDraft] = useState("");
  const [state, setState] = useState<Conversation>(EMPTY);
  const [epoch, setEpoch] = useState(0);
  const generation = useRef(0);

  useEffect(() => {
    const forget = () => {
      generation.current += 1;
      setState(EMPTY);
      setDraft("");
      setEpoch((value) => value + 1);
    };
    const stopChanged = onSessionChanged(forget);
    const stopLost = onSessionLost(() => {
      generation.current += 1;
      setState({ ...EMPTY, status: "signed-out" });
      setDraft("");
    });
    return () => {
      stopChanged();
      stopLost();
    };
  }, []);

  const load = useCallback(async () => {
    const mine = generation.current;
    const apply = (next: Conversation) => {
      if (generation.current === mine) setState(next);
    };
    try {
      await authClient.session();
      const turns = await assistantClient.history();
      apply({ ...EMPTY, status: "ready", turns });
    } catch (error) {
      if (signedOut(error)) apply({ ...EMPTY, status: "signed-out" });
      else apply({ ...EMPTY, status: "unavailable", failure: { message: message(error), text: "" } });
    }
  }, []);

  // Cada apertura vuelve a comprobar la sesión: pudo cambiar en otra pestaña.
  useEffect(() => {
    if (open) void load();
  }, [open, epoch, load]);

  const send = useCallback(async (text: string, retry = false) => {
    const mine = generation.current;
    const update = (change: (current: Conversation) => Conversation) => {
      if (generation.current === mine) setState(change);
    };
    update((current) => ({
      ...current,
      pending: true,
      failure: null,
      turns: retry ? current.turns : [...current.turns, { role: "customer", text, guides: [] }],
    }));
    setDraft("");
    try {
      const reply: Turn = await assistantClient.send(text);
      update((current) => {
        const turns = [...current.turns];
        const mineAt = turns.map((turn) => turn.role).lastIndexOf("customer");
        const sent = turns[mineAt];
        if (sent && reply.echo !== undefined) turns[mineAt] = { ...sent, text: reply.echo };
        return { ...current, pending: false, turns: [...turns, reply] };
      });
    } catch (error) {
      update((current) => ({ ...current, pending: false, failure: { message: message(error), text } }));
    }
  }, []);

  const clear = useCallback(async () => {
    const mine = generation.current;
    try {
      await assistantClient.clear();
      if (generation.current === mine) setState((current) => ({ ...current, turns: [], failure: null }));
    } catch (error) {
      if (generation.current === mine) {
        setState((current) => ({ ...current, failure: { message: message(error), text: "" } }));
      }
    }
  }, []);

  const controls = useMemo(
    () => ({
      openAssistant: (text?: string) => {
        if (text) setDraft(text);
        setOpen(true);
      },
    }),
    [],
  );

  return (
    <AssistantContext.Provider value={controls}>
      {children}
      {open ? (
        <AssistantPanel
          conversation={state}
          draft={draft}
          onDraft={setDraft}
          onSend={(text, retry) => {
            void send(text, retry);
          }}
          onClear={() => {
            void clear();
          }}
          onReload={() => {
            setState(EMPTY);
            void load();
          }}
          onClose={() => {
            setOpen(false);
          }}
        />
      ) : null}
    </AssistantContext.Provider>
  );
}
