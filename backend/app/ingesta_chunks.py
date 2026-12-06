import asyncio

from app.database import close_mongo_connection, connect_to_mongo, get_database
from app.services.embeddings import IncrustadorMiniLM
from app.services.ingesta_chunks import ingerir_guia


async def _ejecutar() -> None:
    await connect_to_mongo()
    try:
        incrustador = IncrustadorMiniLM()
        guias = 0
        chunks = 0
        cursor = get_database()["guias"].find({})
        async for guia in cursor:
            chunks += await ingerir_guia(guia, incrustador)
            guias += 1
        print(f"Guías ingeridas: {guias}. Chunks escritos: {chunks}.")
    finally:
        await close_mongo_connection()


def main() -> None:
    asyncio.run(_ejecutar())


if __name__ == "__main__":
    main()
