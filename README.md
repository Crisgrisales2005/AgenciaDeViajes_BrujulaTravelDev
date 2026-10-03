# Brújula Travel

Backend de la agencia de viajes. Expone la API que consume la interfaz en `AgenciaDeViajes_BrujulaTravelUI`.

La API usa **FastAPI** y guarda los datos en **MongoDB**. Por ahora solo está la estructura: carpetas, conexión y el chequeo `GET /health`. Los recursos (destinos, reservas u otros) los agrega el grupo cuando definan qué necesita el front.

El puerto por defecto es **3000**, el mismo que usa la UI cuando `VITE_API_URL` está vacío. El front corre en `http://localhost:5173`; CORS ya lo permite.

## Estructura

```text
.
├── .gitignore
├── README.md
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
| `backend/app/` | `main.py` crea la API, abre CORS hacia el front, conecta MongoDB al arrancar y registra los controladores. `config.py` lee `backend/.env`. `database.py` abre y cierra el cliente de MongoDB. |
| `backend/app/models/` | Forma del JSON de cada recurso. Vacía a propósito: aquí se agrega un modelo cuando el grupo defina los campos. `health.py` solo describe la respuesta de `/health`. |
| `backend/app/repository/` | Acceso a MongoDB. `base.py` trae buscar por id y listar, y traduce `_id` al campo `id`. Cada colección nueva hereda de `BaseRepository`. |
| `backend/app/services/` | Reglas del recurso, entre el controlador y el repositorio. `errors.py` deja listas las excepciones de base no disponible y recurso no encontrado. |
| `backend/app/controllers/` | Rutas HTTP. Hoy solo está `/health`. Cada recurso nuevo suma su archivo y se registra en `main.py`. |
| Raíz del repositorio | `.gitignore` y este README. El `.gitignore` excluye `.env`, entornos virtuales y cachés de Python. |

Una petición recorre las capas así: el **controller** recibe el HTTP, el **service** aplica la regla, el **repository** lee MongoDB y el **model** fija la forma de la respuesta.

El `id` que conviene devolver al front es el `_id` de MongoDB. `BaseRepository` ya hace esa conversión.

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

La interfaz, en el otro repositorio, se arranca con `npm run dev` y queda en `http://localhost:5173`. Con `VITE_API_URL` vacío ya apunta a este backend. Las rutas de negocio se publican aquí cuando el grupo las defina, y la UI las registra en `src/infrastructure/http/endpoints.js`.

## Añadir un recurso

1. En `models/`, define los campos que la pantalla va a leer.
2. En `repository/`, crea una clase que herede de `BaseRepository` y asigna `collection_name`.
3. En `services/`, expón las acciones que el front necesita (`listar`, `obtener`).
4. En `controllers/`, publica las rutas bajo `/api/...` y registra el router en `app/main.py`.
5. En la UI, añade la misma ruta en `src/infrastructure/http/endpoints.js`.
