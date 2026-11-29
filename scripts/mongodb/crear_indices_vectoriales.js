// Crea los dos índices de búsqueda vectorial de Atlas. No crea ningún otro:
// el plan gratuito admite 3 en total.
//
// Uso (desde la raíz, con backend/.env exportado):
//   set -a && source backend/.env && set +a
//   mongosh "$MONGO_URI" --file scripts/mongodb/crear_indices_vectoriales.js
//
// Si createSearchIndex falla, la definición que hay que pegar en la interfaz
// de Atlas es la misma que imprime este archivo.

const LIMITE_BUSQUEDA = 3;

function entero(nombre, porDefecto) {
  const valor = process.env[nombre];
  if (valor === undefined || String(valor).trim() === "") return porDefecto;
  const numero = Number(valor);
  return Number.isFinite(numero) ? numero : porDefecto;
}

function texto(nombre, porDefecto) {
  const valor = process.env[nombre];
  if (valor === undefined || String(valor).trim() === "") return porDefecto;
  return String(valor).trim();
}

const DB_NAME = process.env.MONGO_DB_NAME || "brujula_travel";
const DIM_TEXTO = entero("EMBEDDING_DIMENSIONS", 384);
const DIM_IMAGEN = entero("EMBEDDING_IMAGE_DIMENSIONS", 512);
const SIMILITUD = texto("VECTOR_SIMILARITY", "cosine");
const NOMBRE_CHUNKS = texto("VECTOR_INDEX_CHUNKS", "vector_chunks");
const NOMBRE_IMAGENES = texto("VECTOR_INDEX_IMAGENES", "vector_imagenes");

const definicionChunks = {
  fields: [
    { type: "vector", path: "embedding", numDimensions: DIM_TEXTO, similarity: SIMILITUD },
    { type: "filter", path: "metadatos.idioma" },
    { type: "filter", path: "metadatos.fecha" },
    { type: "filter", path: "metadatos.etiquetas" },
    { type: "filter", path: "metadatos.destino_id" },
    { type: "filter", path: "estrategia_chunking" },
    { type: "filter", path: "doc_id" },
  ],
};

const definicionImagenes = {
  fields: [
    { type: "vector", path: "embedding", numDimensions: DIM_IMAGEN, similarity: SIMILITUD },
  ],
};

const dbx = db.getSiblingDB(DB_NAME);
print(`Base de datos: ${DB_NAME}`);

function instrucciones(coleccion, nombre, definicion) {
  print("");
  print(`Créalo en Atlas, en la base ${DB_NAME}:`);
  print("  1. Search → Create Search Index → JSON Editor.");
  print(`  2. Colección: ${coleccion}. Nombre del índice: ${nombre}.`);
  print("  3. Pega esta definición y créalo:");
  printjson(definicion);
}

function comoLista(resultado) {
  if (Array.isArray(resultado)) return resultado;
  if (resultado && typeof resultado.toArray === "function") return resultado.toArray();
  if (resultado && typeof resultado[Symbol.iterator] === "function") return Array.from(resultado);
  return [];
}

function indicesDe(coleccion) {
  try {
    if (typeof coleccion.getSearchIndexes !== "function") {
      return { soporta: false, indices: [] };
    }
    return { soporta: true, indices: comoLista(coleccion.getSearchIndexes()) };
  } catch (error) {
    const mensaje = String(error.message || error);
    const noExiste = /not supported|no such command|unknown command|not found/i.test(mensaje);
    return { soporta: !noExiste, indices: [], error: mensaje };
  }
}

function contarBusqueda() {
  let total = 0;
  let soporta = true;
  dbx.getCollectionNames().forEach((nombre) => {
    const resultado = indicesDe(dbx.getCollection(nombre));
    if (!resultado.soporta) soporta = false;
    total += resultado.indices.length;
  });
  return { total, soporta };
}

function activo(indice) {
  if (!indice) return false;
  const estado = String(indice.status || "").toUpperCase();
  return indice.queryable === true || estado === "READY" || estado === "ACTIVE";
}

function asegurar(coleccion, nombre, definicion) {
  const actuales = indicesDe(coleccion);
  const existente = actuales.indices.find((indice) => indice.name === nombre);
  if (existente) {
    print(`= ${nombre} ya existe en ${coleccion.getName()} (${existente.status || "sin estado"})`);
    return existente;
  }

  const conteo = contarBusqueda();
  if (conteo.soporta && conteo.total >= LIMITE_BUSQUEDA) {
    print(`No se crea ${nombre}: el plan gratuito admite ${LIMITE_BUSQUEDA} índices de búsqueda y ya hay ${conteo.total}.`);
    instrucciones(coleccion.getName(), nombre, definicion);
    return null;
  }

  try {
    if (typeof coleccion.createSearchIndex !== "function") {
      throw new Error("createSearchIndex no está disponible en este mongosh.");
    }
    coleccion.createSearchIndex(nombre, "vectorSearch", definicion);
    print(`+ ${nombre} en ${coleccion.getName()}`);
    const creado = indicesDe(coleccion).indices.find((indice) => indice.name === nombre);
    return creado || { name: nombre, status: "PENDING" };
  } catch (error) {
    print(`Error al crear ${nombre}: ${error.message || error}`);
    instrucciones(coleccion.getName(), nombre, definicion);
    return null;
  }
}

function probar(coleccion, nombre, dimensiones, indice, obligatoria) {
  if (!activo(indice)) {
    const estado = indice ? (indice.status || "sin estado") : "ausente";
    print(`Consulta de ${nombre}: el índice no está activo (${estado}). Atlas todavía puede estar construyéndolo. Vuelve a ejecutar el script cuando figure como activo.`);
    return;
  }

  const muestra = coleccion.findOne({
    $expr: { $eq: [{ $size: { $ifNull: ["$embedding", []] } }, dimensiones] },
  });
  if (!muestra) {
    if (obligatoria) {
      print(`Consulta de ${nombre}: el índice está activo, pero no hay un embedding de ${dimensiones} dimensiones. Ingesta una guía y vuelve a ejecutar el script.`);
    } else {
      print(`Consulta de ${nombre}: no hay un embedding de ${dimensiones} dimensiones. Se omite la consulta.`);
    }
    return;
  }

  const resultados = coleccion.aggregate([
    {
      $vectorSearch: {
        index: nombre,
        path: "embedding",
        queryVector: muestra.embedding,
        numCandidates: 20,
        limit: 3,
      },
    },
    {
      $project: {
        texto: { $ifNull: ["$chunk_texto", "$url"] },
        estrategia_chunking: 1,
        score: { $meta: "vectorSearchScore" },
      },
    },
  ]);
  const filas = comoLista(resultados);

  const aparece = filas.some((documento) => documento._id.equals(muestra._id));
  print(`Consulta de ${nombre}: ${filas.length} resultado(s). El documento de origen ${aparece ? "apareció" : "no apareció"}.`);
  filas.forEach((documento) => {
    const estrategia = documento.estrategia_chunking ? ` ${documento.estrategia_chunking}` : "";
    print(`  - ${documento._id}${estrategia} ${documento.texto || ""} score=${documento.score}`);
  });
}

const indiceChunks = asegurar(dbx.chunks, NOMBRE_CHUNKS, definicionChunks);
const indiceImagenes = asegurar(dbx.chunk_imagenes, NOMBRE_IMAGENES, definicionImagenes);

print("");
probar(dbx.chunks, NOMBRE_CHUNKS, DIM_TEXTO, indiceChunks, true);
probar(dbx.chunk_imagenes, NOMBRE_IMAGENES, DIM_IMAGEN, indiceImagenes, false);
