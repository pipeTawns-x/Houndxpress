import { useState } from "react";
import type { FormEvent } from "react";
import { useLocation, useNavigate } from "react-router";
import { authClient } from "../services/auth.ts";
import { useDocumentTitle } from "../hooks/useDocumentTitle.ts";
import { Button } from "../components/ui/Button.tsx";
import { TextField } from "../components/ui/fields.tsx";

/**
 * A dónde volver después de entrar. Solo rutas internas sin `..`, barras
 * invertidas ni otro origen; el panel es solo para el personal.
 */
function returnPath(from: unknown, isStaff: boolean): string {
  const fallback = isStaff ? "/panel" : "/mis-envios";
  const path =
    typeof from === "object" && from !== null && "pathname" in from ? from.pathname : from;
  if (typeof path !== "string" || !/^\/(?![/\\])/.test(path) || /\\|\.\.|%|\s/.test(path)) return fallback;
  if (/^\/(?:acceso)?(?:\/|$|\?)/.test(path) || (!isStaff && /^\/panel(?:\/|$|\?)/.test(path))) return fallback;
  return path;
}

export default function Access() {
  useDocumentTitle("Iniciar sesión");
  const navigate = useNavigate();
  const location = useLocation();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const form = event.currentTarget;
    const data = new FormData(form);
    const rawUsername = data.get("username");
    const username = typeof rawUsername === "string" ? rawUsername.trim() : "";
    const rawPassword = data.get("password");
    const password = typeof rawPassword === "string" ? rawPassword : "";
    if (!username || !password) {
      setError("Escribe tu usuario y contraseña.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const user = await authClient.login(username, password);
      form.reset();
      const state: unknown = location.state;
      const from = typeof state === "object" && state !== null && "from" in state ? state.from : null;
      await navigate(returnPath(from, user.isStaff), { replace: true });
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "No se pudo iniciar sesión.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="access-page container">
      <div className="access-page__intro">
        <img src="/media/cabecera-acceso.webp" alt="" width={1344} height={768} fetchPriority="high" />
        <h1>
          Todo el recorrido.
          <br />
          Un solo control.
        </h1>
        <p>Clientes: consulta tus envíos y habla con el asistente. Personal: opera las guías desde el panel.</p>
      </div>
      <form
        className="access-page__form"
        onSubmit={(event) => {
          void submit(event);
        }}
        aria-label="Iniciar sesión"
      >
        <h2>Inicia sesión</h2>
        <TextField label="Usuario" name="username" autoComplete="username" required />
        <TextField
          label="Contraseña"
          name="password"
          type="password"
          autoComplete="current-password"
          required
        />
        <Button type="submit" loading={busy}>
          Entrar
        </Button>
        {error ? (
          <p role="alert" className="notice notice--danger">
            {error}
          </p>
        ) : null}
        <p>La sesión se verifica en el servidor. No compartas tus credenciales.</p>
      </form>
    </section>
  );
}
