# 05 · Dirección visual animada

Complementa [04 · Sistema de diseño](04-sistema-de-diseno.md). Donde se contradigan en escala o movimiento, manda este documento.

## Concepto: «La ruta a la hora azul»

El sitio se recorre como un envío: empieza en una escena a pantalla completa, sigue una carga por las cinco etapas y termina en la persona que pregunta por su paquete. Un solo efecto grande por pantalla; lo demás son detalles de respuesta.

Lectura del encargo: rediseño de un sitio público de logística para quien vende o compra en línea, con lenguaje cinematográfico y de lujo sobrio, sobre la marca existente (marino, aqua y logotipo). Variación 7, movimiento 7, densidad 3.

## Escala y color

| Estilo | Tamaño | Peso y ajuste |
|---|---|---|
| Titular de portada | `clamp(2.75rem, 7.6vw, 6.5rem)` / 0.98 | Plus Jakarta Sans 800, -0.04em, una palabra de acento |
| Titular de página | `clamp(2.5rem, 6vw, 5rem)` / 1 | 800, -0.035em |
| Titular de sección | `clamp(2.25rem, 5vw, 4.25rem)` / 1.02 | 700, -0.035em |
| Texto | 1rem a 1.125rem / 1.6, máximo 60 caracteres | Inter 400 |

Paleta: la de 04, sin colores nuevos. Dos registros que dan el ritmo: **noche** (`navy-950`, texto blanco, acento `aqua-500`) para portada, recorrido, red y encabezados; **papel** (blanco y `surface`, texto `navy-800`, acento `aqua-700`) para servicios, respuestas y formularios. Radios: 999 px en botones y 20 px en superficies.

## Movimiento

| Qué se mueve | Para qué | Duración y curva | Con movimiento reducido |
|---|---|---|---|
| Escena de portada: recorte lateral y acercamiento leve | Cambiar de servicio sin cortar el contexto | 1100 ms, `cubic-bezier(.76,0,.24,1)` | Cambio inmediato |
| Barra de progreso de la escena (7 s) | Decir cuándo cambia; se detiene en pausa, fuera de pantalla o al usar las miniaturas | 7 s lineal | No avanza sola |
| Recorrido fijo de cinco etapas | Cada etapa se detiene bajo el encabezado y la siguiente la cubre | CSS `position: sticky`; la imagen se asienta con `animation-timeline` | Lista de cinco bloques, sin fijar |
| Rutas de la red | Mostrar que salen de Laredo y Miami | Ligado al scroll, `clip-path` | Dibujadas |
| Detalle de servicio | Abrir la comparación sin salir del inicio | 450 ms, `cubic-bezier(.16,1,.3,1)` | Aparece sin desplazamiento |
| Hoja del asistente | Entra desde la derecha; en móvil ocupa la pantalla | 420 ms | Aparece sin desplazamiento |
| Botones y enlaces | Confirmar la pulsación | 160 ms `ease-out`, escala 0.97 | Sin escala |

Pendiente de instalar `motion` y `lenis`: la transición de elemento compartido del detalle de servicio, el avance ligado al scroll y el desplazamiento suave. La página está completa sin ellas.

Solo se animan `transform`, `opacity` y `clip-path`. Nada crea estilos en línea que la CSP (`style-src 'self'`) bloquee.

## Referencia de cada sección

Solo se toman ideas; no se copia código, imágenes, textos ni marca, así que no se hereda ninguna licencia. Todo el SCSS y React es propio.

| Sección | Referencia | Qué se toma | Qué se evita | Licencia si se adapta código |
|---|---|---|---|---|
| Portada | `https://motionsite.ai/?template=haulix-freight` | Vehículo a sangre, titular de dos líneas con acento, escenas con progreso y miniaturas | Cifras y promesas inventadas | No se adapta |
| Buscador en la portada | Prompt «Logistics Freight» de Motion Sites (`referencias-diseno.md`, patrón P01) | El campo de guía como acción principal | Formulario escondido bajo el pliegue | No se adapta |
| Recorrido de etapas | NOLITH Freight Intelligence Hero, `https://horizonx.so/explore` | Capítulos con respaldo estático | Secuestrar el scroll | No se adapta |
| Red de cobertura | Haulix, sección de rutas | El mapa es la imagen | Imagen sobre imagen | No se adapta |
| Servicios | Bento de `https://horizonx.so/explore` | Mosaico asimétrico que abre detalle | Carrusel plano | No se adapta |
| Encabezados interiores | `https://aengel.io` | Asimetría del titular e imagen propia por página | La misma plantilla seis veces | No se adapta |
| Asistente | `https://21st.dev` (`infiniterraetincelle/support-inbox`) y la hoja lateral de Carni | Hoja lateral, sugerencias y tarjeta de estado | Texto de la respuesta como HTML o enlaces | No se adapta |
| Tablero del panel | `https://21st.dev/@uvain/components/kanban-board` | Columnas con nombre y contador, tarjetas compactas | Arrastre como única forma de mover | No se adapta |

## Lo que no se hace

Sin GSAP (su licencia no es MIT), sin cifras ni promesas que no estén en `content/`, sin imagen encima de otra imagen y sin repetir una imagen en dos espacios.
