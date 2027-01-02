# M66 · Entregable 12: integración del frontend con la API

Lección "Proyecto Empresa Aliada - M66 Entregable 12". El código está en `frontend/`.

## Requisitos y evidencia

| Lo que pide la consigna | Dónde está |
|---|---|
| Axios centralizado, con la URL base del backend | [`frontend/src/services/apiClient.ts`](../../../frontend/src/services/apiClient.ts), una sola instancia |
| Formulario que registra con POST y evita duplicados o campos vacíos | [`RegisterGuideForm.tsx`](../../../frontend/src/components/panel/RegisterGuideForm.tsx) |
| Panel con guías activas, en tránsito y entregadas | [`StageSummary.tsx`](../../../frontend/src/components/panel/StageSummary.tsx), con datos de `GET /api/v1/guides/summary/` |
| Lista con estado, origen y destino, y avance con PUT | [`GuidesTable.tsx`](../../../frontend/src/components/panel/GuidesTable.tsx) y [`StageBoard.tsx`](../../../frontend/src/components/panel/StageBoard.tsx) |
| Los cambios se reflejan en los demás componentes | Redux en [`frontend/src/store/`](../../../frontend/src/store/); flujo probado en [`PanelFlow.test.tsx`](../../../frontend/src/pages/PanelFlow.test.tsx) |
| Manejo de errores | Conexión, sesión, datos inválidos y conflictos, cada uno con su mensaje |
| URL de la aplicación desplegada | **Pendiente.** La imagen (`Dockerfile.production`) y la configuración (`render.yaml`) están listas |

## Cómo revisarlo

1. Sigue los pasos 1 y 2 de la [ficha de M64](../m64/README.md#cómo-revisarlo).
2. Entra en <http://localhost:8080/acceso> con la cuenta `revisor`.
3. Registra una guía y avánzala: el resumen y la lista cambian sin recargar.
4. Pruebas: `docker compose run --rm --no-deps pantallas npm test`. Resultado esperado: 362 pruebas en verde.
