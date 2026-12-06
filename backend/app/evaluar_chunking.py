import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime, timezone

from app.evaluacion_consultas import CONSULTAS, GUIAS, GuiaEvaluacion
from app.services.chunking import ESTRATEGIA_FIXED, ESTRATEGIA_ORACIONES, ESTRATEGIAS

# Métrica, escrita antes de medir. Una consulta acierta si la guía esperada
# aparece entre los K primeros chunks. Las dos estrategias usan este mismo K
# y el mismo corpus.
K_RESULTADOS = 5
METRICA = "acierto si la guía esperada aparece entre los 5 primeros chunks"


@dataclass
class Fragmento:
    doc_id: object
    guia: str
    texto: str
    puntaje: float


@dataclass
class Medicion:
    pregunta: str
    guia_esperada: str
    esperado_id: object
    recuperados: dict[str, list[Fragmento]]


@dataclass
class Caso:
    pregunta: str
    guia_esperada: str
    estrategia: str
    puesto: int
    fragmento: Fragmento
    motivo: str


def acierta(doc_ids: list, esperado: object) -> bool:
    """True solo si el id esperado está entre los K primeros."""
    return esperado in list(doc_ids)[:K_RESULTADOS]


def puesto(doc_ids: list, esperado: object) -> int:
    """Puesto 1 es el primero. Si no entra en los K, el puesto es K + 1."""
    ids = list(doc_ids)[:K_RESULTADOS]
    if esperado not in ids:
        return K_RESULTADOS + 1
    return ids.index(esperado) + 1


def pedidos_de_busqueda() -> list[tuple[str, int, dict]]:
    """Las dos estrategias piden el mismo número de resultados."""
    return [
        (estrategia, K_RESULTADOS, {"estrategia_chunking": estrategia})
        for estrategia in ESTRATEGIAS
    ]


def totales(filas: list[Medicion]) -> dict[str, int]:
    conteos = {estrategia: 0 for estrategia in ESTRATEGIAS}
    for fila in filas:
        for estrategia in ESTRATEGIAS:
            ids = [fragmento.doc_id for fragmento in fila.recuperados[estrategia]]
            if acierta(ids, fila.esperado_id):
                conteos[estrategia] += 1
    return conteos


def _celda(fragmentos: list[Fragmento], esperado: object) -> str:
    ids = [fragmento.doc_id for fragmento in fragmentos]
    marca = "sí" if acierta(ids, esperado) else "no"
    propio = next(
        (fragmento.puntaje for fragmento in fragmentos[:K_RESULTADOS] if fragmento.doc_id == esperado),
        None,
    )
    if propio is None:
        return marca
    return f"{marca} {propio:.2f}"


def formatear_tabla(filas: list[Medicion]) -> str:
    lineas = [
        f"{'consulta':<48} {'guía esperada':<42} {'fixed-size':<12} {'sentence-aware':<14}",
    ]
    for fila in filas:
        fija = _celda(fila.recuperados[ESTRATEGIA_FIXED], fila.esperado_id)
        oraciones = _celda(fila.recuperados[ESTRATEGIA_ORACIONES], fila.esperado_id)
        lineas.append(
            f"{fila.pregunta[:46]:<48} {fila.guia_esperada[:40]:<42} {fija:<12} {oraciones:<14}"
        )
    conteos = totales(filas)
    cantidad = len(filas)
    lineas.append(
        f"{'Total':<48} {'':<42} {conteos[ESTRATEGIA_FIXED]}/{cantidad:<10} "
        f"{conteos[ESTRATEGIA_ORACIONES]}/{cantidad}"
    )
    return "\n".join(lineas)


def peor_caso(filas: list[Medicion]) -> Caso:
    """La consulta en la que la guía esperada quedó más abajo."""
    elegido: Caso | None = None
    for fila in filas:
        for estrategia in ESTRATEGIAS:
            fragmentos = fila.recuperados[estrategia]
            ids = [fragmento.doc_id for fragmento in fragmentos]
            lugar = puesto(ids, fila.esperado_id)
            if elegido is not None and lugar <= elegido.puesto:
                continue
            if fragmentos:
                primero = fragmentos[0]
            else:
                primero = Fragmento(None, "(sin fragmentos)", "(sin fragmentos)", 0.0)
            if primero.doc_id != fila.esperado_id:
                motivo = (
                    "Otra guía compartía las palabras de la pregunta, así que el vector la acercó "
                    "aunque el dato no era el de la guía esperada."
                )
            else:
                motivo = "La guía esperada salió primera en esta estrategia."
            elegido = Caso(
                pregunta=fila.pregunta,
                guia_esperada=fila.guia_esperada,
                estrategia=estrategia,
                puesto=lugar,
                fragmento=primero,
                motivo=motivo,
            )
    if elegido is None:
        raise ValueError("No hay consultas para analizar.")
    return elegido


def explicar(caso: Caso) -> str:
    return (
        f"Peor caso: «{caso.pregunta}». La guía esperada «{caso.guia_esperada}» "
        f"quedó en el puesto {caso.puesto} con {caso.estrategia}. "
        f"El primer fragmento pertenece a «{caso.fragmento.guia}». "
        f"El texto recuperado fue: {caso.fragmento.texto} "
        f"{caso.motivo}"
    )


def estrategia_por_defecto(conteos: dict[str, int]) -> str:
    """La que suma más aciertos. Si empatan, sentence-aware."""
    if conteos[ESTRATEGIA_FIXED] > conteos[ESTRATEGIA_ORACIONES]:
        return ESTRATEGIA_FIXED
    return ESTRATEGIA_ORACIONES


def concluir(conteos: dict[str, int]) -> str:
    """El texto sale de los totales de la corrida."""
    fija = conteos[ESTRATEGIA_FIXED]
    oraciones = conteos[ESTRATEGIA_ORACIONES]
    ganadora = estrategia_por_defecto(conteos)
    if oraciones > fija:
        contraste = (
            "La hipótesis de la sección 6.1 se cumple: sentence-aware suma más aciertos "
            "porque no separa un dato de su sujeto."
        )
    elif fija > oraciones:
        contraste = (
            "La hipótesis de la sección 6.1 no se cumple en esta corrida: se esperaba que "
            "sentence-aware superara a fixed-size por no separar un dato de su sujeto, "
            "y fixed-size sumó más aciertos."
        )
    else:
        contraste = (
            "Empatan, así que se mantiene sentence-aware. La hipótesis de la sección 6.1 "
            "esperaba que sentence-aware superara a fixed-size por no separar un dato de su sujeto; "
            "estos aciertos no muestran esa ventaja."
        )
    return (
        f"{ganadora} queda por defecto: sentence-aware {oraciones} aciertos y "
        f"fixed-size {fija} aciertos. {contraste}"
    )


def informe(filas: list[Medicion]) -> str:
    conteos = totales(filas)
    return "\n".join(
        [
            METRICA,
            formatear_tabla(filas),
            "",
            explicar(peor_caso(filas)),
            "",
            concluir(conteos),
            f"ESTRATEGIA_POR_DEFECTO={estrategia_por_defecto(conteos)}",
        ]
    )


async def _asegurar_guia(db, guia: GuiaEvaluacion, incrustador) -> object:
    from app.services.ingesta_chunks import ingerir_guia

    existente = await db.guias.find_one({"titulo": guia.titulo})
    cambio = False
    if existente is None:
        destino = await db.destinos.find_one({"nombre": guia.destino})
        if destino is None:
            insertado = await db.destinos.insert_one(
                {
                    "nombre": guia.destino,
                    "descripcion": f"Destino usado en la evaluación de chunking: {guia.destino}.",
                    "ubicacion": {"pais": "Colombia"},
                }
            )
            destino_id = insertado.inserted_id
        else:
            destino_id = destino["_id"]
        documento = {
            "titulo": guia.titulo,
            "idioma": "es",
            "fecha": datetime(2026, 10, 10, tzinfo=timezone.utc),
            "contenido": guia.contenido,
            "destino_id": destino_id,
            "destino_nombre": guia.destino,
            "etiquetas": list(guia.etiquetas),
        }
        resultado = await db.guias.insert_one(documento)
        documento["_id"] = resultado.inserted_id
        existente = documento
        cambio = True
    elif existente.get("contenido") != guia.contenido:
        await db.guias.update_one({"_id": existente["_id"]}, {"$set": {"contenido": guia.contenido}})
        existente = await db.guias.find_one({"_id": existente["_id"]})
        cambio = True

    doc_id = existente["_id"]
    if not cambio:
        for estrategia in ESTRATEGIAS:
            cantidad = await db.chunks.count_documents(
                {"doc_id": doc_id, "estrategia_chunking": estrategia}
            )
            if cantidad == 0:
                cambio = True
                break
    if cambio:
        await ingerir_guia(existente, incrustador)
        print(f"Ingerida: {guia.titulo}")
    else:
        print(f"Ya estaba: {guia.titulo}")
    return doc_id


def _filas(ids: dict[str, object], recuperados: dict[str, dict[str, list[Fragmento]]]) -> list[Medicion]:
    filas = []
    for consulta in CONSULTAS:
        filas.append(
            Medicion(
                pregunta=consulta.pregunta,
                guia_esperada=consulta.guia,
                esperado_id=ids[consulta.guia],
                recuperados=recuperados[consulta.pregunta],
            )
        )
    return filas


async def _esperar_indice(db, doc_id: object) -> None:
    """Atlas indexa con retraso. Sin esta espera la medición solo ve los chunks viejos."""
    from app.repository.chunks import ChunkRepository

    chunk = await db.chunks.find_one(
        {"doc_id": doc_id, "estrategia_chunking": ESTRATEGIA_ORACIONES},
        {"embedding": 1},
    )
    if chunk is None or not chunk.get("embedding"):
        return
    for _ in range(30):
        hits = await ChunkRepository.buscar_similares(
            chunk["embedding"],
            1,
            {"estrategia_chunking": ESTRATEGIA_ORACIONES},
        )
        if hits and (hits[0].get("metadatos") or {}).get("doc_id") == doc_id:
            print("Índice listo.")
            return
        await asyncio.sleep(2)
    raise RuntimeError("El índice vectorial no alcanzó a indexar los chunks nuevos.")


async def _medir(ids: dict[str, object], incrustador) -> list[Medicion]:
    from app.repository.chunks import ChunkRepository

    titulos = {doc_id: titulo for titulo, doc_id in ids.items()}
    recuperados: dict[str, dict[str, list[Fragmento]]] = {}
    for consulta in CONSULTAS:
        vector = incrustador.incrustar([consulta.pregunta])[0]
        por_estrategia: dict[str, list[Fragmento]] = {}
        for estrategia, limite, filtro in pedidos_de_busqueda():
            crudos = await ChunkRepository.buscar_similares(vector, limite, filtro)
            fragmentos = []
            for crudo in crudos:
                metadatos = crudo.get("metadatos") or {}
                doc_id = metadatos.get("doc_id")
                fragmentos.append(
                    Fragmento(
                        doc_id=doc_id,
                        guia=titulos.get(doc_id) or str(metadatos.get("destino_nombre") or doc_id),
                        texto=str(crudo.get("texto") or ""),
                        puntaje=float(crudo.get("puntaje") or 0.0),
                    )
                )
            por_estrategia[estrategia] = fragmentos
        recuperados[consulta.pregunta] = por_estrategia
    return _filas(ids, recuperados)


async def _ejecutar() -> None:
    from app.database import close_mongo_connection, connect_to_mongo, get_database
    from app.services.embeddings import IncrustadorMiniLM

    await connect_to_mongo()
    try:
        incrustador = IncrustadorMiniLM()
        larga = next(guia for guia in GUIAS if guia.larga)
        registro = logging.getLogger("transformers.tokenization_utils_base")
        registro.disabled = True
        try:
            tokens = len(incrustador.codificar(larga.contenido))
        finally:
            registro.disabled = False
        print(f"La guía «{larga.titulo}» tiene {tokens} tokens. La ventana fija es 256.")
        if tokens <= 256:
            raise RuntimeError("La guía larga no supera la ventana de 256 tokens.")
        db = get_database()
        ids = {}
        for guia in GUIAS:
            ids[guia.titulo] = await _asegurar_guia(db, guia, incrustador)
        await _esperar_indice(db, ids[GUIAS[-1].titulo])
        filas = await _medir(ids, incrustador)
        print(informe(filas))
    finally:
        await close_mongo_connection()


def main() -> None:
    asyncio.run(_ejecutar())


if __name__ == "__main__":
    main()
