import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.controllers import (
    busqueda_router,
    destino_router,
    guia_router,
    health_router,
    incidente_router,
    paquete_router,
    rag_router,
    reporte_router,
    resena_router,
    reserva_router,
    usuario_router,
)
from app.controllers.errores import registrar_manejadores
from app.database import close_mongo_connection, connect_to_mongo
from app.services.embeddings import precargar


@asynccontextmanager
async def lifespan(_: FastAPI):
    await connect_to_mongo()
    # En otro hilo: la API ya atiende mientras cargan los modelos de búsqueda (unos 20 s en CPU).
    threading.Thread(target=precargar, name="precarga-modelos", daemon=True).start()
    yield
    await close_mongo_connection()


app = FastAPI(
    title="Brújula Travel API",
    description="Backend de la agencia de viajes Brújula Travel.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origenes_cors,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Accept", "Content-Type"],
)

registrar_manejadores(app)
app.include_router(health_router)
app.include_router(destino_router)
app.include_router(guia_router)
app.include_router(busqueda_router)
app.include_router(rag_router)
app.include_router(usuario_router)
app.include_router(paquete_router)
app.include_router(reserva_router)
app.include_router(resena_router)
app.include_router(incidente_router)
app.include_router(reporte_router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=settings.app_env == "development",
    )
