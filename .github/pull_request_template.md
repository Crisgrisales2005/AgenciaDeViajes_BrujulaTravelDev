## Qué cambia

HU: <!-- por ejemplo HU-RES-001 -->

<!-- Resumen corto del cambio y de las decisiones tomadas. -->

## Definición de terminado

- [ ] Recorre las cuatro capas: models → repository (hereda de `BaseRepository`) → services → controllers
- [ ] La ruta se publica bajo `/api/...`, el router se exporta en `controllers/__init__.py` y se incluye en `main.py`
- [ ] Devuelve `id` (string) y nunca `_id`
- [ ] Se probó en `/docs`; si la UI la usa, la misma ruta está en `src/infrastructure/http/endpoints.js`
- [ ] Hay pruebas automáticas y `python -m pytest` pasa sin conectarse a Atlas
- [ ] Si la consulta filtra u ordena, hay un índice en `scripts/mongodb/crear_indices.js`
- [ ] No hay secretos (`MONGO_URI`, claves de API) en el código ni en el commit
- [ ] Todos los criterios de aceptación de la HU están cumplidos

## Cómo probarlo

<!-- Endpoints, datos de prueba o pasos para revisarlo. -->
