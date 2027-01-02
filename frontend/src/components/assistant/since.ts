/** Minutos transcurridos desde una fecha ISO; `null` si la fecha no se entiende. */
export function minutesSince(iso: string, now = Date.now()): number | null {
  const time = Date.parse(iso);
  return Number.isNaN(time) ? null : Math.max(0, Math.floor((now - time) / 60_000));
}

export function sinceLabel(minutes: number): string {
  if (minutes < 1) return "leído hace menos de un minuto";
  return `leído hace ${String(minutes)} ${minutes === 1 ? "minuto" : "minutos"}`;
}
