from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.config import settings
from app.services.errors import BaseDeDatosNoDisponible

client: AsyncIOMotorClient | None = None
database: AsyncIOMotorDatabase | None = None


async def connect_to_mongo() -> None:
    """Abre el cliente de MongoDB si MONGO_URI y MONGO_DB_NAME están definidos."""
    global client, database
    if not settings.mongo_configurado:
        client = None
        database = None
        return

    client = AsyncIOMotorClient(settings.mongo_uri)
    database = client[settings.mongo_db_name]


async def close_mongo_connection() -> None:
    """Cierra el cliente al apagar la aplicación."""
    global client, database
    if client is not None:
        client.close()
    client = None
    database = None


def get_database() -> AsyncIOMotorDatabase:
    """Devuelve la base activa. Los repositorios la usan para cada consulta."""
    if database is None:
        raise BaseDeDatosNoDisponible(
            "MongoDB no está conectado. Completa MONGO_URI y MONGO_DB_NAME en backend/.env."
        )
    return database


async def ping_database() -> bool:
    """Comprueba que el servidor de MongoDB responde."""
    if client is None:
        return False
    await client.admin.command("ping")
    return True
