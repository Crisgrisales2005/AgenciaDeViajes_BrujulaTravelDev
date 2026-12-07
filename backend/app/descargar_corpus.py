"""HU-DAT-002: descarga el corpus de guías (Wikivoyage) e imágenes (Wikimedia Commons).

Uso, desde backend/ (no necesita .env ni MongoDB):
    python -m app.descargar_corpus

Escribe app/corpus/guias.json y app/corpus/imagenes.json. Esos archivos se versionan: la carga
(python -m app.cargar_corpus) lee de ahí, así que es repetible y no depende de la red.

Licencias: el texto de Wikivoyage es CC BY-SA (se lee de la API de cada wiki) y cada imagen trae
su autor y su licencia desde Commons; solo se aceptan licencias libres. Cada guía es una sección
de un artículo y guarda la URL de esa sección, la revisión y la licencia, como pide la atribución.
"""

import json
import re
import sys
import time
from collections.abc import Iterable
from pathlib import Path
from typing import Any
from urllib.parse import quote

import httpx

CARPETA = Path(__file__).parent / "corpus"
ARCHIVO_GUIAS = CARPETA / "guias.json"
ARCHIVO_IMAGENES = CARPETA / "imagenes.json"

# Wikimedia rechaza clientes sin un User-Agent descriptivo. Es genérico a propósito: no lleva datos personales.
CABECERAS = {"User-Agent": "BrujulaTravelCorpus/1.0 (proyecto academico; https://www.mediawiki.org/wiki/API:Etiquette)"}
PAUSA = 0.5  # segundos entre peticiones, para no cargar las API públicas
MINIMO_PALABRAS = 80  # una sección más corta no aporta como guía

# (destino de la agencia, idioma, título del artículo en Wikivoyage)
ARTICULOS = [
    ("Cartagena de Indias", "en", "Cartagena (Colombia)"),
    ("Cartagena de Indias", "es", "Cartagena de Indias"),
    ("Santa Marta", "en", "Santa Marta"),
    ("Santa Marta", "es", "Santa Marta"),
    ("Parque Tayrona", "en", "Tayrona National Park"),
    ("Parque Tayrona", "es", "Parque Nacional Natural Tayrona"),
    ("San Andrés", "en", "San Andrés"),
    ("San Andrés", "es", "San Andrés (Colombia)"),
    ("Medellín", "en", "Medellín"),
    ("Medellín", "es", "Medellín"),
    ("Salento", "en", "Salento"),
    ("Salento", "es", "Salento (Colombia)"),
    ("Salento", "en", "Valle de Cocora"),  # el valle queda en Salento
    ("Salento", "es", "Valle de Cocora"),
    ("Bogotá", "en", "Bogotá"),
    ("Bogotá", "es", "Bogotá"),
    ("Villa de Leyva", "en", "Villa de Leyva"),  # no hay artículo en español
    ("Cali", "en", "Cali"),
    ("Cali", "es", "Cali"),
    ("Leticia", "en", "Leticia"),
    ("Leticia", "es", "Leticia"),
    # El santuario queda en Ipiales y no tiene artículo propio ("Las Lajas" en Wikivoyage es una playa de Panamá).
    ("Santuario de Las Lajas", "en", "Ipiales"),
    ("Santuario de Las Lajas", "es", "Ipiales"),
]

# Encabezado de Wikivoyage -> etiqueta. Las secciones que no están aquí (Connect, Cope, Contacto...) se omiten.
ETIQUETA_SECCION = {
    "en": {
        "Understand": "historia", "Get in": "transporte", "Get around": "transporte", "Fees and permits": "consejos",
        "See": "atracciones", "Do": "actividades", "Learn": "cultura", "Buy": "compras", "Eat": "gastronomia",
        "Drink": "noche", "Sleep": "alojamiento", "Respect": "cultura", "Stay safe": "seguridad",
        "Stay healthy": "salud", "Go next": "excursiones",
    },
    "es": {
        "Comprender": "historia", "Entender": "historia", "Llegar": "transporte", "Entrar": "transporte",
        "Desplazarse": "transporte", "Ver": "atracciones",
        "Vea y haga": "atracciones", "Hacer": "actividades", "Aprender": "cultura", "Comprar": "compras",
        "Comer": "gastronomia", "Beber": "noche", "Beber y salir": "noche", "Dormir": "alojamiento",
        "Seguridad": "seguridad", "Salud": "salud", "Siguiente destino": "excursiones", "Alrededores": "excursiones",
    },
}
INTRODUCCION = {"en": "Overview", "es": "Introducción"}
SECCION_CON_FOTOS = {"en": "See", "es": "Ver"}

# Etiquetas comunes a todas las guías de un destino (mismo vocabulario en los dos idiomas, para filtrar).
ETIQUETAS_DESTINO = {
    "Cartagena de Indias": ["caribe", "ciudad"], "Santa Marta": ["caribe", "playa"],
    "Parque Tayrona": ["caribe", "parque"], "San Andrés": ["caribe", "isla"], "Medellín": ["ciudad", "andina"],
    "Salento": ["pueblo", "cafe"], "Bogotá": ["ciudad", "andina"], "Villa de Leyva": ["pueblo", "andina"],
    "Cali": ["ciudad", "salsa"], "Leticia": ["selva", "amazonia"],
    "Santuario de Las Lajas": ["santuario", "andina"],
}

# Imágenes elegidas a mano en Commons (las búsquedas automáticas traen fotos de otros lugares). Pie propio en español.
IMAGENES = {
    "Cartagena de Indias": [
        ("Castillo San Felipe de Barajas, Cartagena 27.jpg", "Castillo de San Felipe de Barajas"),
        ("View of Cartagena from Convento de Santa Cruz de la Popa 01.jpg", "Cartagena desde el convento de La Popa"),
        ("Casitas en Cartagena, Colombia.jpg", "Casas de colores en la ciudad amurallada"),
        ("Baluarte de Santiago CTG 11 2019 2493.jpg", "Baluarte de Santiago Apóstol en la muralla"),
        ("Puesta de sol en la Bahía de Cartagena de Indias.jpg", "Puesta de sol en la bahía de Cartagena"),
        ("Domo Iglesia San Pedro Claver CTG 11 2019 2638.jpg", "Cúpula de la iglesia de San Pedro Claver"),
    ],
    "Santa Marta": [
        ("Catedral de Santa Marta (11).JPG", "Catedral Basílica de Santa Marta"),
        ("Taganga, Santa Marta, Colombia.jpg", "Bahía de Taganga"),
        ("Vista general de la playa de El Rodadero.jpg", "Playa de El Rodadero"),
        ("Quinta de San Pedro Alejandrino.jpg", "Quinta de San Pedro Alejandrino"),
        ("Minca street.jpg", "Calle de Minca, en la Sierra Nevada"),
        ("Boats Taganga Harbour.jpg", "Lanchas en el puerto de Taganga"),
    ],
    "Parque Tayrona": [
        ("116 Tayrona Cabo San Juan Colombia.JPG", "Cabo San Juan del Guía"),
        ("Mirador del Cabo San Juan de Guía.jpg", "Mirador del Cabo San Juan del Guía"),
        ("110 Playa Arrecifes Tayrona Colombia.JPG", "Playa Arrecifes"),
        ("La Piscinita - Parque Nacional Natural Tayrona -3.jpg", "La Piscinita"),
        ("Pueblito Chairama Parque Tayrona.JPG", "Pueblito Chairama, sitio arqueológico tairona"),
        ("Tayrona Beach.jpg", "Playa del Tayrona al amanecer"),
    ],
    "San Andrés": [
        ("Johnny Cay desde San Andrés.jpg", "Johnny Cay visto desde San Andrés"),
        ("Islote Johnny Cay.JPG", "Islote Johnny Cay"),
        ("Hoyo soplador, San Andres.jpg", "Hoyo Soplador"),
        ("Acuario de San Andres Islas.jpg", "Cayo Acuario"),
        ("San Andrés, Colombia.jpg", "Playa de San Luis"),
        ("Atardecer en San Andres Isla.JPG", "Atardecer en San Andrés"),
    ],
    "Medellín": [
        ("Plaza Botero - Medellín - Colombia 2024.jpg", "Plaza Botero"),
        ("Comuna 13, Medellín 06.jpg", "Comuna 13 (San Javier)"),
        ("Graffiti in Comuna 13, Medellín 03.jpg", "Grafiti en la Comuna 13"),
        ("Pueblito Paisa Medellín.JPG", "Pueblito Paisa en el cerro Nutibara"),
        ("Panorámica de Medellín desde metrocable.jpg", "Medellín desde el metrocable"),
        ("Parque Explora (Medellín, Colombia).JPG", "Parque Explora"),
    ],
    "Salento": [
        ("View of Salento, Colombia 03.jpg", "Salento desde el mirador Alto de la Cruz"),
        ("Carrera 6, Salento 02.jpg", "Carrera 6, la calle principal de Salento"),
        ("Valle de Cocora, Colombia 05.jpg", "Valle de Cocora"),
        ("Valle de Cocora, Colombia 03.jpg", "Palma de cera en el valle de Cocora"),
        ("Jeeps Willys in Cocora Valley, Colombia.jpg", "Jeeps Willys en el valle de Cocora"),
        ("Salento-by-Night.jpg", "Salento de noche"),
    ],
    "Bogotá": [
        ("Bogotá, Monserrate, 2023-06 CN-02.jpg", "Bogotá al atardecer desde Monserrate"),
        ("Funicular de Monserrate (Bogotá).jpg", "Funicular de Monserrate"),
        ("Museo del Oro - Bogotá 14.jpg", "Museo del Oro"),
        ("Bogotá, La Candelaria, 2023-06 CN-01.jpg", "Casas de La Candelaria"),
        ("Plaza de Bolívar en Bogotá (Colombia).jpg", "Plaza de Bolívar"),
        ("Primatial Cathedral of Bogotá 01.jpg", "Catedral Primada de Colombia"),
    ],
    "Villa de Leyva": [
        ("Plaza Mayor, Villa de Leyva 02.jpg", "Plaza Mayor de Villa de Leyva"),
        ("Casa Terracota by Octavio Mendoza Morales.jpg", "Casa Terracota"),
        ("Pozos azules Villa de Leyva.jpg", "Pozos Azules"),
        ("Door in Villa de Leyva.jpg", "Puerta colonial"),
        ("Fachada CASA MUSEO ANTONIO NARIÑO.jpg", "Casa Museo Antonio Nariño"),
        ("Atardecer en el paisaje rural de Villa de Leyva - Boyacá.jpg", "Paisaje rural de Villa de Leyva al atardecer"),
    ],
    "Cali": [
        ("Monumento a Cristo Rey (Cali).JPG", "Monumento a Cristo Rey"),
        ("Iglesia La Ermita - Avenida Colombia.JPG", "Iglesia La Ermita"),
        ("El Gato del Río Sculptures in Cali 01.jpg", "El Gato del Río y sus gatas"),
        ("Barrio San Antonio, Cali 01.jpg", "Calles del barrio San Antonio"),
        ("Bulevar del Río Cali, Zona centro de Cali 03.jpg", "Bulevar del río Cali"),
        ("Carlos Dussan Gomez cali desde La torre.jpg", "Cali desde la Torre de Cali"),
    ],
    "Leticia": [
        ("Leticia, Colombia and Tabatinga, Brazil border 1.jpg", "Frontera entre Leticia y Tabatinga"),
        ("Sunset in Leticia, Amazonas, Colombia 01.jpg", "Atardecer en Leticia"),
        ("Leticia Parque de los-Micos.jpg", "Isla de los Micos"),
        ("Puerto Nariño Departamento del Amazonas.jpg", "Puerto Nariño sobre el río Amazonas"),
        ("Vista de Puerto Nariño desde torre panorámica.JPG", "Puerto Nariño desde la torre panorámica"),
        ("Leticia 01.jpg", "Tres Fronteras, Leticia"),
    ],
    "Santuario de Las Lajas": [
        ("Santuario de Las Lajas, Ipiales, Colombia, 2015-07-21, DD 21-23 HDR.jpg",
         "Santuario de Las Lajas sobre el cañón del río Guáitara"),
        ("Santuario de Las Lajas, Ipiales, Colombia, 2015-07-21, DD 19.JPG", "Fachada del santuario desde el puente"),
        ("Interior del Santuario de Las Lajas. Ipiales, Nariño..JPG", "Interior del santuario"),
        ("Santuario lajas.JPG", "El santuario iluminado de noche"),
        ("Santuario de Las Lajas, Ipiales, Colombia, 2015-07-21, DD 38-40 HDR.JPG", "Cascada junto al río Guáitara"),
        ("Santuario de Las Lajas, Ipiales, Colombia, 2015-07-21, DD 08.JPG", "Placas de agradecimiento en el camino al santuario"),
    ],
}

LICENCIA_LIBRE = re.compile(r"^(CC BY(-SA)? [\d.]+|CC0( 1\.0)?|Public domain)$", re.I)
# Sección del artículo: == X ==. Algunos artículos (es:Ipiales) las escriben como = X =.
_ENCABEZADO = re.compile(r"^={1,2} *([^=].*?) *={1,2}$", re.M)
_ENCABEZADO_N = re.compile(r"^={3,} *(.*?) *={3,}$", re.M)


# ───────────── Partes puras (se prueban sin red) ─────────────


def _limpiar(texto: str) -> str:
    """Los subtítulos (=== X ===) pasan a ser una línea "X:"; se quitan líneas vacías repetidas."""
    texto = _ENCABEZADO_N.sub(lambda m: f"{m.group(1)}:" if m.group(1) else "", texto)
    lineas = [linea.strip() for linea in texto.splitlines()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lineas)).strip()


def secciones(extracto: str, idioma: str) -> list[tuple[str, str, str]]:
    """(encabezado original, etiqueta, texto) de cada sección útil del artículo, en orden.

    La introducción cuenta como una sección más. Las que tienen menos de MINIMO_PALABRAS se omiten,
    y si un encabezado se repite sus textos se unen.
    """
    partes = _ENCABEZADO.split(extracto)
    resultado: dict[str, tuple[str, str]] = {}
    candidatos = [(INTRODUCCION[idioma], partes[0])] + list(zip(partes[1::2], partes[2::2], strict=True))
    for encabezado, cuerpo in candidatos:
        etiqueta = "general" if encabezado == INTRODUCCION[idioma] else ETIQUETA_SECCION[idioma].get(encabezado)
        if etiqueta is None:
            continue
        texto = _limpiar(cuerpo)
        if encabezado in resultado:
            texto = f"{resultado[encabezado][1]}\n\n{texto}"
        resultado[encabezado] = (etiqueta, texto)
    return [(encabezado, etiqueta, texto) for encabezado, (etiqueta, texto) in resultado.items()
            if len(texto.split()) >= MINIMO_PALABRAS]


def nombre_corto(titulo_articulo: str) -> str:
    """'Cartagena (Colombia)' -> 'Cartagena'."""
    return re.sub(r"\s*\(.*?\)\s*$", "", titulo_articulo)


def licencia_corta(url: str, texto: str) -> str:
    """https://creativecommons.org/licenses/by-sa/4.0/ -> 'CC BY-SA 4.0'."""
    coincide = re.search(r"/licenses/([a-z-]+)/([\d.]+)", url or "")
    return f"CC {coincide.group(1).upper()} {coincide.group(2)}" if coincide else texto


def guias_de_articulo(destino: str, idioma: str, pagina: dict[str, Any], licencia: str) -> list[dict[str, Any]]:
    url = pagina["fullurl"]
    revision = pagina["revisions"][0]
    guias = []
    for encabezado, etiqueta, texto in secciones(pagina.get("extract", ""), idioma):
        es_intro = encabezado == INTRODUCCION[idioma]
        etiquetas = list(dict.fromkeys([etiqueta, *ETIQUETAS_DESTINO[destino]]))
        guias.append({
            "clave": f"{idioma}:{pagina['title']}:{encabezado}",
            "destino": destino,
            "idioma": idioma,
            "titulo": f"{nombre_corto(pagina['title'])}: {encabezado}",
            "fecha": revision["timestamp"][:10],
            "etiquetas": etiquetas,
            "contenido": texto,
            "fuente": {
                "nombre": f"Wikivoyage ({idioma})",
                "url": url if es_intro else f"{url}#{quote(encabezado.replace(' ', '_'), safe='_')}",
                "licencia": licencia,
                "autor": "Colaboradores de Wikivoyage",
                "revision": revision["revid"],
            },
        })
    return guias


def _texto_html(html: str | None) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html or "")).strip()


def _sin_rastreo(url: str) -> str:
    return url.split("?", 1)[0]


# ───────────── Descarga ─────────────


def _api(cliente: httpx.Client, base: str, **parametros: Any) -> dict[str, Any]:
    respuesta = cliente.get(f"{base}/w/api.php", params={"format": "json", "formatversion": 2, **parametros})
    respuesta.raise_for_status()
    time.sleep(PAUSA)
    return respuesta.json()


def descargar_guias(cliente: httpx.Client) -> list[dict[str, Any]]:
    licencias: dict[str, str] = {}
    guias: list[dict[str, Any]] = []
    for destino, idioma, titulo in ARTICULOS:
        base = f"https://{idioma}.wikivoyage.org"
        if idioma not in licencias:
            derechos = _api(cliente, base, action="query", meta="siteinfo", siprop="rightsinfo")["query"]["rightsinfo"]
            licencias[idioma] = licencia_corta(derechos.get("url", ""), derechos.get("text", ""))
        datos = _api(cliente, base, action="query", titles=titulo, redirects=1, prop="extracts|revisions|info",
                     explaintext=1, exsectionformat="wiki", rvprop="timestamp|ids", inprop="url")
        pagina = datos["query"]["pages"][0]
        if pagina.get("missing"):
            print(f"  ! No existe {idioma}:{titulo}; se omite.")
            continue
        nuevas = guias_de_articulo(destino, idioma, pagina, licencias[idioma])
        print(f"  {idioma}  {titulo:<32} {len(nuevas):>2} guía(s)")
        guias.extend(nuevas)
    return guias


def _por_lotes(elementos: list[str], tamano: int = 50) -> Iterable[list[str]]:
    for inicio in range(0, len(elementos), tamano):
        yield elementos[inicio:inicio + tamano]


def _imageinfo(cliente: httpx.Client, archivos: list[str], ancho: int) -> dict[str, dict[str, Any]]:
    info: dict[str, dict[str, Any]] = {}
    for lote in _por_lotes(archivos):
        datos = _api(cliente, "https://commons.wikimedia.org", action="query", titles="|".join(f"File:{a}" for a in lote),
                     prop="imageinfo", iiprop="url|extmetadata", iiurlwidth=ancho,
                     iiextmetadatafilter="Artist|LicenseShortName|LicenseUrl")
        normalizados = {n["to"]: n["from"] for n in datos["query"].get("normalized", [])}
        for pagina in datos["query"]["pages"]:
            nombre = normalizados.get(pagina["title"], pagina["title"]).removeprefix("File:")
            if not pagina.get("missing") and pagina.get("imageinfo"):
                info[nombre] = pagina["imageinfo"][0]
    return info


def descargar_imagenes(cliente: httpx.Client) -> list[dict[str, Any]]:
    archivos = [archivo for lista in IMAGENES.values() for archivo, _ in lista]
    grandes = _imageinfo(cliente, archivos, 960)  # estándar de miniaturas de Wikimedia: 960 y 330
    miniaturas = _imageinfo(cliente, archivos, 330)
    imagenes = []
    for destino, lista in IMAGENES.items():
        for archivo, pie in lista:
            info = grandes.get(archivo)
            if info is None or archivo not in miniaturas:
                print(f"  ! No se encontró {archivo}; se omite.")
                continue
            meta = info.get("extmetadata", {})
            licencia = _texto_html(meta.get("LicenseShortName", {}).get("value"))
            autor = _texto_html(meta.get("Artist", {}).get("value"))
            if not LICENCIA_LIBRE.match(licencia) or not autor:
                print(f"  ! {archivo}: licencia '{licencia}' o autor vacío; se omite.")
                continue
            imagenes.append({
                "archivo": archivo,
                "destino": destino,
                "pie": pie,
                "url": _sin_rastreo(info["thumburl"]),
                "miniatura_url": _sin_rastreo(miniaturas[archivo]["thumburl"]),
                "autor": autor[:200],
                "licencia": licencia,
                "fuente_url": info["descriptionurl"],
            })
    return imagenes


def main() -> int:
    CARPETA.mkdir(exist_ok=True)
    with httpx.Client(headers=CABECERAS, timeout=30, follow_redirects=True) as cliente:
        try:
            print("Guías de Wikivoyage:")
            guias = descargar_guias(cliente)
            print("Imágenes de Wikimedia Commons:")
            imagenes = descargar_imagenes(cliente)
        except httpx.HTTPError as error:
            print(f"No se pudo descargar el corpus: {error}")
            return 1
    ARCHIVO_GUIAS.write_text(json.dumps(guias, ensure_ascii=False, indent=1), encoding="utf-8")
    ARCHIVO_IMAGENES.write_text(json.dumps(imagenes, ensure_ascii=False, indent=1), encoding="utf-8")
    idiomas = sorted({guia["idioma"] for guia in guias})
    print(f"\n{len(guias)} guías ({', '.join(idiomas)}) y {len(imagenes)} imágenes guardadas en {CARPETA}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
