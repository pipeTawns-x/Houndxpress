import { createContext, useContext } from "react";

export interface AssistantControls {
  /** Abre el asistente, opcionalmente con una pregunta ya escrita. */
  openAssistant: (draft?: string) => void;
}

export const AssistantContext = createContext<AssistantControls>({ openAssistant: () => undefined });

export const useAssistant = () => useContext(AssistantContext);
