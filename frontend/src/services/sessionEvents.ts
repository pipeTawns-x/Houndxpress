const SESSION_LOST = "hound:session-lost";

/** Avisa a la interfaz que la API rechazó la sesión de personal. */
export function notifySessionLost() {
  window.dispatchEvent(new Event(SESSION_LOST));
}

export function onSessionLost(listener: () => void) {
  window.addEventListener(SESSION_LOST, listener);
  return () => window.removeEventListener(SESSION_LOST, listener);
}

const SESSION_CHANGED = "hound:session-changed";

// Las demás pestañas comparten la cookie: si aquí cambia la cuenta, allá también.
const otherTabs = typeof BroadcastChannel === "undefined" ? null : new BroadcastChannel(SESSION_CHANGED);
if (otherTabs) {
  otherTabs.onmessage = () => {
    window.dispatchEvent(new Event(SESSION_CHANGED));
  };
}

/** Avisa, en todas las pestañas, que alguien entró o salió: lo de la cuenta anterior debe olvidarse. */
export function notifySessionChanged() {
  window.dispatchEvent(new Event(SESSION_CHANGED));
  otherTabs?.postMessage(null);
}

export function onSessionChanged(listener: () => void) {
  window.addEventListener(SESSION_CHANGED, listener);
  return () => window.removeEventListener(SESSION_CHANGED, listener);
}
