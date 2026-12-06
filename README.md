# Brújula Travel

Backend de la agencia de viajes. Expone la API que consume la interfaz en `AgenciaDeViajes_BrujulaTravelUI`.

La API usa **FastAPI** y guarda los datos en **MongoDB**. Las colecciones están definidas en `scripts/mongodb/crear_colecciones.js`. Encima de ese esquema ya están los destinos, las guías con sus fotos, la búsqueda, el asistente y el historial de consultas.

El puerto por defecto es **3000**, el mismo que usa la UI cuando `VITE_API_URL` está vacío. El front corre en `http://localhost:5173`; CORS ya lo permite.

## Estructura

```text
.
├── .gitignore
├── README.md
├── scripts/
│   └── mongodb/
│       └── crear_colecciones.js
└── backend/
    ├── .env
    ├── .env.example
    ├── requirements.txt
    └── app/
        ├── main.py
        ├── config.py
        ├── database.py
        ├── models/
        ├── repository/
        ├── services/
        └── controllers/
```

### Qué va en cada carpeta

| Ruta | Contenido |
| --- | --- |
| `backend/` | Servidor: dependencias, variables de entorno y el paquete `app`. |
| `backend/app/` | `main.py` crea la API, abre CORS hacia el front, conecta MongoDB al arrancar, registra los manejadores de error y los controladores. `config.py` lee `backend/.env`. `database.py` abre y cierra el cliente de MongoDB. |
| `backend/app/models/` | Forma del JSON de cada recurso. Los campos salen del validador de `scripts/mongodb/crear_colecciones.js`. `health.py` solo describe la respuesta de `/health`. |
| `backend/app/repository/` | Acceso a MongoDB. `base.py` busca por id y lista con `skip`, `limit` y exclusión de campos (por ejemplo `embedding`), y traduce `_id` al campo `id`. Un id que no es ObjectId lanza `IdentificadorInvalido`. Cada colección nueva hereda de `BaseRepository`. |
| `backend/app/services/` | Reglas del recurso, entre el controlador y el repositorio. `errors.py` deja listas las excepciones de base no disponible, recurso no encontrado e identificador inválido. Los controladores las traducen a 503, 404 y 422 con el mismo JSON `{error, mensaje}`. |
| `backend/app/controllers/` | Rutas HTTP. `errores.py` traduce las excepciones de dominio a `{error, mensaje}`: 404, 422 y 503. Cada recurso tiene su archivo y se registra en `main.py`. |
| `scripts/mongodb/` | `crear_colecciones.js` crea las 12 colecciones y su validador. Es la fuente del esquema de todo el proyecto. |
| Raíz del repositorio | `.gitignore`, este README y `scripts/`. El `.gitignore` excluye `.env`, entornos virtuales, cachés de Python y `backend/tests/`. |

Una petición recorre las capas así: el **controller** recibe el HTTP, el **service** aplica la regla, el **repository** lee MongoDB y el **model** fija la forma de la respuesta.

El `id` que conviene devolver al front es el `_id` de MongoDB. `BaseRepository` ya hace esa conversión.

## Colecciones

El esquema de MongoDB vive en `scripts/mongodb/crear_colecciones.js`. Cualquier modelo, repositorio o documento de ejemplo tiene que caber en ese validador. El script es re-ejecutable: si la colección ya existe, solo actualiza el validador.

Desde la raíz del repositorio, con `MONGO_URI` y `MONGO_DB_NAME` definidos (los mismos de `backend/.env`):

```bash
MONGO_DB_NAME=brujula_travel mongosh "$MONGO_URI" --file scripts/mongodb/crear_colecciones.js
```

| Colección | Qué guarda |
| --- | --- |
| `destinos` | Nombre, descripción y ubicación (`pais`, `region`). Puede llevar promedio y total de reseñas. |
| `guias` | Texto de la guía, idioma, fecha, destino (`destino_id`, `destino_nombre`), etiquetas e imágenes embebidas. |
| `chunks` | Fragmentos de una guía. Estrategias: `fixed-size` y `sentence-aware`. Embedding de texto de 384 dimensiones. |
| `chunk_imagenes` | Imagen ligada a una guía y a un destino. Estado `pendiente`, `procesada` o `error`. Si está procesada, exige embedding de 512 dimensiones y modelo. |
| `hoteles` | Hotel de un destino, con estrellas y habitaciones. |
| `proveedores` | Nombre, tipo (`aerolinea`, `transporte_terrestre`, `operador_turistico`) y contacto. |
| `paquetes` | Producto vendible. El itinerario tiene tantos días como `duracion` (1 a 7). |
| `usuarios` | Nombre y documento. Historial de consultas, máximo 50. |
| `agentes` | Nombre, correo, código y sede. |
| `reservas` | Usuario, agente y paquete, con precio pactado. Estados: `pendiente`, `confirmada`, `pagada`, `cancelada`, `completada`. La suma de pagos no supera el total y la fecha de viaje no es anterior a la de reserva. |
| `resenas` | Calificación de 1 a 5 de un usuario sobre un destino. |
| `incidentes` | Reporte de una reserva. `resuelto` exige `solucion`; `abierto` no la lleva. |

Las decisiones que se pueden cambiar sin tocar el resto del script están en `CONFIG`: nombre de la colección de imágenes, métodos de pago (incluye `pse`), tipos de proveedor y de transporte, y estados de reserva. Las dimensiones de los embeddings y el tope de `n_tokens` salen de `backend/.env` (`EMBEDDING_DIMENSIONS`, `EMBEDDING_IMAGE_DIMENSIONS`, `MAX_TOKENS_CHUNK`); si no están definidas, el script usa 384, 512 y 512. El tipo de transporte no tiene lista cerrada.

## Índices vectoriales

El plan gratuito de Atlas admite 3 índices de búsqueda en el clúster. `scripts/mongodb/crear_indices_vectoriales.js` crea solo dos:

- `chunks`: vector de `EMBEDDING_DIMENSIONS` (384) con similitud coseno, y filtros `metadatos.idioma`, `metadatos.fecha`, `metadatos.etiquetas`, `metadatos.destino_id`, `estrategia_chunking` y `doc_id`.
- `chunk_imagenes`: vector de `EMBEDDING_IMAGE_DIMENSIONS` (512) con similitud coseno, sin filtros.

Desde la raíz, con las variables de `backend/.env` exportadas:

```bash
set -a && source backend/.env && set +a
mongosh "$MONGO_URI" --file scripts/mongodb/crear_indices_vectoriales.js
```

Si el índice ya existe, no lo vuelve a crear. Si ya hay 3 índices de búsqueda y falta alguno de estos, no crea otro. Si `createSearchIndex` falla, el script imprime la definición. En Atlas se crea igual: Search, Create Search Index, JSON Editor, la colección que indica el mensaje, el nombre (`vector_chunks` o `vector_imagenes`) y ese JSON.

Al final intenta una consulta `$vectorSearch`. Si el índice todavía no está activo, lo dice y no da la consulta por buena: hay que volver a ejecutar el script cuando Atlas lo marque como activo. Si está activo y ya hay un chunk con embedding, usa ese vector como consulta y el documento de origen tiene que aparecer entre los tres primeros resultados. La línea `Consulta de vector_chunks: N resultado(s). El documento de origen apareció.` es la prueba. En las imágenes la consulta solo corre si ya hay un embedding de 512 dimensiones.

## Variables de entorno

`backend/.env` es el archivo que lee la aplicación. Se entrega con los campos vacíos y no se sube a git.

`backend/.env.example` muestra los mismos campos con valores de referencia.

| Variable | Uso |
| --- | --- |
| `MONGO_URI` | Cadena de conexión. En local suele ser `mongodb://localhost:27017`. En Atlas es una URI `mongodb+srv://...`. |
| `MONGO_DB_NAME` | Nombre de la base, por ejemplo `brujula_travel`. |
| `APP_HOST` | Interfaz donde escucha la API. Vacío equivale a `0.0.0.0`. |
| `APP_PORT` | Puerto. Vacío equivale a `3000`, que es el que espera el front. |
| `APP_ENV` | `development` o `production`. Vacío equivale a `development`. |
| `CORS_ORIGINS` | Orígenes del front separados por coma. Vacío permite `http://localhost:5173` y `http://127.0.0.1:5173`. |
| `EMBEDDING_MODEL` | Modelo que vectoriza las guías. Vacío usa `all-MiniLM-L6-v2`. |
| `EMBEDDING_DIMENSIONS` | Tamaño del vector de texto. Vacío usa `384`, que es lo que exige el validador de `chunks`. |
| `GROQ_API_KEY` | Clave de Groq para la respuesta del asistente. Vacía hace que `POST /api/rag` responda 503. |
| `GROQ_MODEL` | Modelo de chat. Vacío usa `openai/gpt-oss-20b`. |
| `EMBEDDING_IMAGE_MODEL` | Modelo de las imágenes. Vacío usa `clip-ViT-B-32`. |
| `EMBEDDING_IMAGE_DIMENSIONS` | Tamaño del vector de imagen. Vacío usa `512`, que es lo que exige el validador de `chunk_imagenes`. |
| `RAG_UMBRAL` | Similitud mínima de un fragmento para usarlo en la respuesta. Vacío usa `0.76`. |
| `RAG_CONTEXTO` | Fragmentos que se recuperan antes de aplicar el umbral. Vacío usa `4`. |
| `RAG_ESTRATEGIA` | `fixed-size` o `sentence-aware`. Vacío, o un valor desconocido, usa `sentence-aware`. |
| `CHUNK_SIZE` | Tokens de cada fragmento fixed-size. Vacío usa `256`. |
| `CHUNK_OVERLAP` | Tokens que se repiten entre fragmentos fixed-size. Vacío usa `50`. Tiene que ser menor que `CHUNK_SIZE`. |
| `SENTENCE_MAX` | Máximo de oraciones por fragmento sentence-aware. Vacío usa `5`. |
| `SENTENCE_OVERLAP` | Oraciones que se repiten entre esos fragmentos. Vacío usa `1`. |
| `MAX_TOKENS_CHUNK` | Tope de tokens de un chunk. Vacío usa `512`, el máximo del validador. |
| `VECTOR_SIMILARITY` | Similitud de los índices vectoriales. Vacío usa `cosine`. |
| `VECTOR_INDEX_CHUNKS` | Nombre del índice de `chunks`. Vacío usa `vector_chunks`. |
| `VECTOR_INDEX_IMAGENES` | Nombre del índice de `chunk_imagenes`. Vacío usa `vector_imagenes`. |

Si `MONGO_URI` o `MONGO_DB_NAME` siguen vacíos, la API arranca igual y `GET /health` responde `base_de_datos: desconectada`.

## Instalación

Requisito: Python 3.11 o superior, y un MongoDB en marcha cuando quieras devolver datos al front.

Desde la raíz del repositorio:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

En Windows, el entorno se activa con `.venv\Scripts\activate`.

Después completa `backend/.env` usando `backend/.env.example` como guía.

### Dependencias (`backend/requirements.txt`)

| Paquete | Para qué se instala |
| --- | --- |
| `fastapi` | Framework de la API: rutas, validación y documentación. |
| `uvicorn[standard]` | Servidor que ejecuta la aplicación. |
| `motor` | Cliente asíncrono de MongoDB. Incluye `pymongo`, que usan los repositorios para los `ObjectId`. |
| `pydantic-settings` | Carga `backend/.env` hacia `app/config.py`. |
| `python-dotenv` | Lectura del archivo `.env` que usa pydantic-settings. |
| `pytest` | Ejecuta las pruebas de `backend/tests`. Esa carpeta no se sube a git. |
| `httpx` | Cliente HTTP del `TestClient` de FastAPI y de la llamada a Groq. |
| `sentence-transformers` | Embeddings de texto (`all-MiniLM-L6-v2`, 384) y de imagen (`clip-ViT-B-32`, 512). |
| `pillow` | Lee la foto que llega a la búsqueda por imagen. |
| `python-multipart` | Permite recibir esa foto como `multipart/form-data`. |

Para actualizar lo que ya está instalado en el entorno virtual:

```bash
pip install -r requirements.txt --upgrade
```

## Ejecución

Con el entorno virtual activo y la terminal en `backend/`:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 3000
```

También puedes lanzarla con:

```bash
python -m app.main
```

En ese caso el host, el puerto y la recarga salen de `.env`.

- API: http://127.0.0.1:3000
- Documentación: http://127.0.0.1:3000/docs
- Estado: http://127.0.0.1:3000/health

La interfaz, en el otro repositorio, se arranca con `npm run dev` y queda en `http://localhost:5173`. Con `VITE_API_URL` vacío ya apunta a este backend. Las rutas que consume están en `src/infrastructure/http/endpoints.js`.

Las pruebas unitarias no abren Atlas ni descargan modelos:

```bash
cd backend
.venv/bin/python -m pytest tests -q
```

En la interfaz, desde su carpeta: `npm test`.

## Rutas

Un id que no es ObjectId responde 422 `identificador_invalido`. Un id válido que no existe responde 404 `recurso_no_encontrado`. Si MongoDB no está configurado, 503 `base_de_datos_no_disponible`.

| Método y ruta | Respuesta |
| --- | --- |
| `GET /health` | Estado de la API y si la base está conectada. |
| `GET /api/destinos` | Lista de destinos. `ciudad` sale de `ubicacion.region` o, si no hay región, del país. |
| `GET /api/destinos/{id}` | Un destino. |
| `GET /api/guias` | Guías con destino e imágenes (`miniatura`, `pie` y `url` si existe). No incluye el texto largo. |
| `GET /api/guias/{id}` | Una guía en una sola lectura: título, idioma, fecha, contenido, etiquetas, destino e imágenes. El nombre del destino y las miniaturas ya viven dentro del documento. |
| `POST /api/search` | Búsqueda. `modo` es `semantico`, `texto` o `imagen`. `limite` va de 1 a 50 y por defecto es 5. Sin coincidencias responde 200 y una lista vacía. |
| `POST /api/search/imagen` | Búsqueda por una foto subida en el campo `archivo`. El archivo no se guarda. |
| `POST /api/rag` | Respuesta del asistente usando solo fragmentos de las guías. Si llega `usuario_id`, la consulta queda en su historial. |
| `GET /api/usuarios/{id}/historial` | Consultas de ese usuario, de la más reciente a la más antigua. Sin consultas responde 200 y `[]`. |

### Búsqueda

`semantico` acepta idioma, rango de fechas, etiquetas, destino y estrategia de chunking. `texto` solo acepta idioma. `imagen` no acepta filtros. Varias etiquetas se combinan. El texto y la semántica devuelven `puntaje`, `texto` y `metadatos`. La imagen devuelve `puntaje`, `url`, `miniatura` y `pie`.

### Asistente e historial

El asistente recupera `RAG_CONTEXTO` fragmentos de la estrategia `RAG_ESTRATEGIA` y se queda con los que pasan `RAG_UMBRAL`. Si ninguno pasa, la respuesta es exactamente `No tengo información sobre ese tema en las guías.` (o el equivalente en inglés). Las fuentes traen guía, destino y fragmento. Sin clave de Groq, o si Groq no responde, la ruta responde 503 y no escribe historial.

Cada entrada del historial guarda `consulta`, `respuesta` y `fecha`. La escritura es un solo `$push` con `$slice: -50`: al guardar la consulta 51 se cae la más antigua, sin leer el arreglo para reescribirlo. El tope también está en el validador de `usuarios`. La lectura solo proyecta `historial_consultas` de ese `_id`.

### Guías, chunks e imágenes

`python -m app.ingesta_chunks` parte las guías en fixed-size (256 tokens, solape 50) y sentence-aware (máximo 5 oraciones, solape 1). Una oración de más de 512 tokens no se parte. `python -m app.evaluar_chunking` mide si la guía esperada aparece entre los 5 primeros. La corrida empató 10/10, así que el asistente se queda en sentence-aware.

`python -m app.ingesta_imagenes` procesa las imágenes en estado `pendiente`, no guarda el archivo y copia el pie y la url dentro de la guía. La miniatura no vive en `chunk_imagenes`: está en `guias.imagenes`.

En Destinos la interfaz carga sola la lista y muestra las fotos en fila, con la descripción debajo. El asistente muestra las últimas consultas del usuario de demostración al entrar. El buscador ofrece texto a texto, texto a imagen e imagen a imagen, con vista previa de la foto antes de buscar.

## Añadir un recurso

Los campos del recurso salen de `scripts/mongodb/crear_colecciones.js`. El `collection_name` del repositorio es el nombre de esa colección (`chunk_imagenes` para las imágenes, no `imagenes`).

1. En `models/`, define los campos que exige el validador de esa colección.
2. En `repository/`, crea una clase que herede de `BaseRepository` y asigna `collection_name`.
3. En `services/`, expón las acciones que el front necesita (`listar`, `obtener`).
4. En `controllers/`, publica las rutas bajo `/api/...` y registra el router en `app/main.py`.
5. En la UI, añade la misma ruta en `src/infrastructure/http/endpoints.js`.
