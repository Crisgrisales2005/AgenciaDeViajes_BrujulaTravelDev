import asyncio

from app.database import close_mongo_connection, connect_to_mongo
from app.services.embeddings import IncrustadorCLIP
from app.services.ingesta_imagenes import DescargadorHttp, copiar_en_guias, procesar_pendientes


async def _ejecutar() -> None:
    await connect_to_mongo()
    try:
        copiadas = await copiar_en_guias()
        print(f"Guías con pie o url copiados: {copiadas}.")
        procesadas, errores = await procesar_pendientes(IncrustadorCLIP(), DescargadorHttp())
        print(f"Imágenes procesadas: {procesadas}. Con error: {errores}.")
    finally:
        await close_mongo_connection()


def main() -> None:
    asyncio.run(_ejecutar())


if __name__ == "__main__":
    main()
