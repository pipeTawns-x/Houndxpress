# M64 · Entregable 11: endpoints de las guías

Lección "Proyecto Empresa Aliada - M64 Entregable 11". El código está en `backend/`.

## Requisitos y evidencia

| Lo que pide la consigna | Dónde está |
|---|---|
| Vistas con viewsets en `views.py` | `GuideViewSet` en [`backend/tracking/api/views.py`](../../../backend/tracking/api/views.py) |
| Prefijo `api/` en el `urls.py` principal | [`backend/config/urls.py`](../../../backend/config/urls.py) |
| `POST api/crear-guia` | Registra la guía con su primera etapa; un número repetido responde 409 |
| `PUT api/actualizar-guia/ID-GUIA` | Avanza a la etapa siguiente, corrige los datos o hace ambas cosas; un salto responde 409 |
| `GET api/obtener-guia/ID-GUIA` | Devuelve la guía y su historial |
| `DELETE api/eliminar-guia/ID-GUIA` | Archiva la guía; su historial se conserva |
| Pruebas con Postman | [`docs/postman/houndxpress.postman_collection.json`](../../postman/houndxpress.postman_collection.json) |

`ID-GUIA` es el número de guía. Las rutas responden igual con y sin la diagonal final y exigen sesión de personal con CSRF.

## Cómo revisarlo

1. Desde la raíz: `docker compose up --build`.
2. En otra terminal: `docker compose exec backend python manage.py loaddata demo_guides` y luego `docker compose exec backend python manage.py create_reviewer`. El segundo imprime el usuario `revisor` y su contraseña.
3. En Postman, importa la colección, escribe esos datos en sus variables y ejecuta las peticiones en orden.
4. Pruebas: `docker compose run --rm pruebas`. Resultado esperado: `Ran 341 tests` y `OK`.

## Además de la consigna

El asistente contesta a cada cliente sobre sus propios envíos y nunca sobre los de otra persona. Su recorrido está en el [diagrama del asistente](../../diagramas/README.md#asistente).
