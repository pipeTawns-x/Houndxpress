# Imágenes del sitio

Generadas en local con FLUX.2 Klein 4B (mflux), 6 pasos, 1344 x 756. Son ilustrativas: no son fotos de operaciones reales de Hound Express.

Tratamiento común: Documentary editorial photograph, shot on a full-frame camera with a 35mm lens, blue hour light, deep navy shadows with aqua and warm amber highlights, natural film grain, realistic materials, calm composition with generous negative space. No text, no letters, no logos, no signage, no readable numbers, no recognizable faces.

| Archivo | Semilla | Escena |
|---|---|---|
| `servicio-cargo.webp` | 4102 | Terminal de contenedores con grúa y camión en espera |
| `servicio-customs.webp` | 4103 | Carril de inspección aduanal al anochecer |
| `servicio-parcel.webp` | 4104 | Centro de clasificación de paquetes con bandas |
| `servicio-ecommerce.webp` | 4105 | Cajas en tarima junto al andén de carga |
| `nosotros-operacion.webp` | 4106 | Sala de control con mapas de rutas abstractos |
| `cobertura-frontera.webp` | 4107 | Corredor carretero por el desierto hacia una ciudad |

## Segunda tanda (rediseño)

Mismo modelo y tratamiento, 6 pasos, 1344 x 768, exportadas con `cwebp`. Las de portada tienen además una variante de 720 px (`-720`). El texto de cada escena es el que se envió al modelo, antes del tratamiento común. El video y el póster anteriores de la portada se retiraron: la portada usa imágenes por escena.

| Archivo | Semilla | Escena |
|---|---|---|
| `hero-cross-border.webp` | 5101 | A long white unmarked semi-truck seen side three-quarter crossing a desert highway bridge, truck in the right half of the frame, empty dusk sky on the left |
| `hero-aereo.webp` | 5132 | A single white unmarked cargo airplane just after takeoff, seen in full from the side, two engines, plain fuselage and plain tail, climbing over runway lights against a wide blue hour sky |
| `hero-ultima-milla.webp` | 5113 | A plain white delivery van seen from behind driving away along a wet city avenue with light trails, van in the right half, rear doors blank without any badge or license plate |
| `hero-almacen.webp` | 5104 | A large logistics warehouse with a yellow forklift on the right, open empty concrete floor on the left |
| `etapa-recepcion.webp` | 5201 | A gloved hand scanning a plain cardboard box with a handheld scanner at a loading dock |
| `etapa-cargado.webp` | 5202 | View inside an open truck trailer being loaded with plain cardboard boxes on pallets |
| `etapa-liberado.webp` | 5203 | A raised barrier gate at a freight checkpoint with an unmarked truck pulling out |
| `etapa-camino.webp` | 5204 | Aerial view of a single unmarked truck on a winding mountain highway |
| `etapa-entregada.webp` | 5225 | A plain cardboard parcel resting on the stone doorstep of a house with a warm porch light, quiet empty garden path behind, no vehicles, no people |
| `detalle-cross-border.webp` | 5301 | Overhead aerial view of parallel lanes of unmarked trucks waiting at a border crossing |
| `detalle-aereo.webp` | 5322 | Unmarked plain cargo pallets wrapped in netting waiting on an airport apron, a single white cargo aircraft far in the distance, no containers, no lettering |
| `detalle-inversa.webp` | 5303 | A returns processing table with opened plain parcels and a handheld scanner, hands working |
| `detalle-ultima-milla.webp` | 5304 | A courier seen from behind carrying several plain parcels along a street |
| `detalle-almacen.webp` | 5305 | A tall warehouse aisle with stacked pallets, one point perspective |
| `servicio-inversa.webp` | 5306 | Returned plain parcels riding a sorting conveyor belt |
| `cabecera-servicios.webp` | 5401 | Aerial view of a container port with stacked unmarked containers and cranes |
| `cabecera-contacto.webp` | 5402 | A logistics operations desk at night with softly glowing blank monitors and a headset |
| `cabecera-preguntas.webp` | 5403 | Macro photograph of plain cardboard parcels moving on metal rollers, shallow depth of field |
| `cabecera-rastreo.webp` | 5404 | A highway interchange seen from above with long exposure light trails |
| `inicio-nosotros.webp` | 5425 | Two coordinators in plain orange safety vests and white hard hats seen from behind, looking over a yard of plain unmarked white semi-trailers with completely blank sides |
| `mis-envios.webp` | 5406 | A wrapped plain parcel on a wooden table next to a window at dusk |
| `cabecera-acceso.webp` | 5407 | A logistics warehouse loading dock at dusk seen from inside, one open bay door framing a parked unmarked white truck, stacked plain cardboard parcels in the foreground, no people |

## Mapa de la red

La silueta de América del mapa (`frontend/src/content/land.ts`) es un trazado propio y simplificado, escrito a mano como pares de longitud y latitud. No usa un conjunto de datos externo y no sirve como cartografía.
