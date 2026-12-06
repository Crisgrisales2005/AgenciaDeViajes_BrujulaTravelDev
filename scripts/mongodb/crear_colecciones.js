// Crea las colecciones con su validador $jsonSchema. Es re-ejecutable: si la colección existe, solo actualiza el validador.
//
// Uso (desde la raíz del repo, con las mismas variables que el backend):
//   MONGO_DB_NAME=brujula_travel mongosh "$MONGO_URI" --file scripts/mongodb/crear_colecciones.js
//
// Fuente: Entrega 1 (Word), secciones 3 y 4.2. Los puntos donde el Word y proyectoBases difieren están en CONFIG.

function entero(nombre, porDefecto) {
  const valor = process.env[nombre];
  if (valor === undefined || String(valor).trim() === "") return porDefecto;
  const numero = Number(valor);
  return Number.isFinite(numero) ? numero : porDefecto;
}

// ───────────── CONFIG (decisiones abiertas: se cambian aquí o en backend/.env) ─────────────
const CONFIG = {
  DB_NAME: process.env.MONGO_DB_NAME || "brujula_travel",
  COL_IMAGENES: "chunk_imagenes",           // proyectoBases la llama "imagenes"
  DIM_TEXTO: entero("EMBEDDING_DIMENSIONS", 384),
  DIM_IMAGEN: entero("EMBEDDING_IMAGE_DIMENSIONS", 512),
  MAX_TOKENS: entero("MAX_TOKENS_CHUNK", 512),
  METODOS_PAGO: ["tarjeta", "transferencia", "efectivo", "pse"],      // proyectoBases: sin "pse"
  TIPOS_PROVEEDOR: ["aerolinea", "transporte_terrestre", "operador_turistico"],
  TIPOS_TRANSPORTE: null,                   // proyectoBases: ["aereo","terrestre","maritimo"]; el Word usa "vuelo". null = sin lista cerrada
  ESTADOS_RESERVA: ["pendiente", "confirmada", "pagada", "cancelada", "completada"],
};
// ──────────────────────────────────────────────────────────────────────────

const dbx = db.getSiblingDB(CONFIG.DB_NAME);
print(`Base de datos: ${CONFIG.DB_NAME}`);

const str = { bsonType: "string", minLength: 1 };
const oid = { bsonType: "objectId" };
const date = { bsonType: "date" };
const url = { bsonType: "string", pattern: "^https?://.+" };
const num = (min, max) => ({ bsonType: ["int", "long", "double"], minimum: min, ...(max !== undefined && { maximum: max }) });
const int = (min, max) => ({ bsonType: ["int", "long", "double"], minimum: min, ...(max !== undefined && { maximum: max }), multipleOf: 1 });
const lang = { bsonType: "string", pattern: "^[a-z]{2}$" };
const tags = { bsonType: "array", uniqueItems: true, items: str };
const enumOr = (lista) => (lista ? { enum: lista } : { bsonType: "string", minLength: 1 });
const email = { bsonType: "string", pattern: "^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$" };

function crear(nombre, validator) {
  if (dbx.getCollectionNames().includes(nombre)) {
    dbx.runCommand({ collMod: nombre, validator, validationLevel: "strict", validationAction: "error" });
    print(`~ ${nombre} (validador actualizado)`);
  } else {
    dbx.createCollection(nombre, { validator, validationLevel: "strict", validationAction: "error" });
    print(`+ ${nombre}`);
  }
}

crear("destinos", { $jsonSchema: {
  bsonType: "object", required: ["nombre", "descripcion", "ubicacion"],
  properties: {
    nombre: str, descripcion: str,
    ubicacion: { bsonType: "object", required: ["pais"], properties: { pais: str, region: { bsonType: "string" } } },
    calificacion_promedio: num(0, 5), total_resenas: int(0),
  } } });

crear("guias", { $jsonSchema: {
  bsonType: "object", required: ["titulo", "idioma", "fecha", "contenido", "destino_id", "destino_nombre"],
  properties: {
    titulo: str, idioma: lang, fecha: date, contenido: str, destino_id: oid, destino_nombre: str, etiquetas: tags,
    // Origen del texto y su licencia (HU-DAT-002). Opcional para las guías escritas por el equipo.
    fuente: { bsonType: "object", required: ["nombre", "url", "licencia"],
      properties: { nombre: str, url: url, licencia: str, autor: { bsonType: "string" }, revision: { bsonType: ["int", "long"] } } },
    imagenes: { bsonType: "array", maxItems: 50, items: {
      bsonType: "object", required: ["imagen_id", "miniatura_url"],
      properties: { imagen_id: oid, miniatura_url: url, url: url, tipo: { bsonType: "string" }, pie: { bsonType: "string" },
        autor: { bsonType: "string" }, licencia: { bsonType: "string" } } } },
  } } });

crear("chunks", { $jsonSchema: {
  bsonType: "object",
  required: ["doc_id", "chunk_index", "estrategia_chunking", "chunk_texto", "embedding", "modelo", "fecha_ingesta", "n_tokens", "metadatos"],
  properties: {
    doc_id: oid, chunk_index: int(0),
    estrategia_chunking: { enum: ["fixed-size", "sentence-aware"] },
    chunk_texto: str, contexto: { bsonType: "string" },
    embedding: { bsonType: "array", minItems: CONFIG.DIM_TEXTO, maxItems: CONFIG.DIM_TEXTO, items: { bsonType: ["double", "int", "long"] } },
    modelo: str, fecha_ingesta: date, n_tokens: int(1, CONFIG.MAX_TOKENS),
    metadatos: { bsonType: "object", required: ["idioma", "fecha"],
      properties: { idioma: lang, fecha: date, etiquetas: tags, destino_id: oid, destino_nombre: { bsonType: "string" } } },
  } } });

crear(CONFIG.COL_IMAGENES, { $and: [
  { $jsonSchema: {
    bsonType: "object", required: ["guia_id", "destino_id", "url", "estado", "fecha_ingesta"],
    properties: {
      guia_id: oid, destino_id: oid, url: url, miniatura_url: url, fuente_url: url,
      pie: { bsonType: "string" }, autor: { bsonType: "string" }, licencia: { bsonType: "string" },
      estado: { enum: ["pendiente", "procesada", "error"] }, error_msg: { bsonType: "string" },
      embedding: { bsonType: "array", minItems: CONFIG.DIM_IMAGEN, maxItems: CONFIG.DIM_IMAGEN, items: { bsonType: ["double", "int", "long"] } },
      modelo: str, fecha_ingesta: date,
    } } },
  { $or: [{ estado: { $ne: "procesada" } }, { $and: [{ embedding: { $exists: true } }, { modelo: { $exists: true } }] }] },
] });

crear("hoteles", { $jsonSchema: {
  bsonType: "object", required: ["nombre", "destino_id", "estrellas", "habitaciones"],
  properties: {
    nombre: str, destino_id: oid, direccion: { bsonType: "string" }, estrellas: int(1, 5),
    habitaciones: { bsonType: "array", minItems: 1, maxItems: 30, items: {
      bsonType: "object", required: ["tipo", "capacidad", "precio_noche"],
      properties: { tipo: str, capacidad: int(1), precio_noche: num(0) } } },
  } } });

crear("proveedores", { $jsonSchema: {
  bsonType: "object", required: ["nombre", "tipo"],
  properties: { nombre: str, tipo: enumOr(CONFIG.TIPOS_PROVEEDOR), contacto: { bsonType: "object", properties: { correo: email, telefono: { bsonType: "string" } } } } } });

crear("paquetes", { $and: [
  { $jsonSchema: {
    bsonType: "object", required: ["nombre", "duracion", "precio", "cupos", "fecha_viaje", "destinos", "itinerario"],
    properties: {
      nombre: str, descripcion: { bsonType: "string" }, duracion: int(1, 7), precio: num(0), cupos: int(0), fecha_viaje: date,
      destinos: { bsonType: "array", minItems: 1, items: { bsonType: "object", required: ["destino_id", "nombre"], properties: { destino_id: oid, nombre: str } } },
      hoteles: { bsonType: "array", items: { bsonType: "object", required: ["hotel_id", "nombre"], properties: { hotel_id: oid, nombre: str } } },
      itinerario: { bsonType: "array", items: { bsonType: "object", required: ["dia", "titulo", "actividades"], properties: {
        dia: int(1), titulo: str,
        actividades: { bsonType: "array", items: { bsonType: "object", required: ["nombre", "hora"],
          properties: { nombre: str, hora: { bsonType: "string", pattern: "^([01]\\d|2[0-3]):[0-5]\\d$" }, descripcion: { bsonType: "string" } } } } } } },
      transportes: { bsonType: "array", items: { bsonType: "object", required: ["tipo", "proveedor_id"],
        properties: { tipo: enumOr(CONFIG.TIPOS_TRANSPORTE), lugar_origen: { bsonType: "string" }, lugar_destino: { bsonType: "string" }, proveedor_id: oid } } },
    } } },
  { $expr: { $eq: [{ $size: "$itinerario" }, "$duracion"] } },   // itinerario = días de duración
] });

crear("usuarios", { $jsonSchema: {
  bsonType: "object", required: ["nombre", "documento", "fecha_registro"],
  properties: {
    nombre: str, documento: str, fecha_nacimiento: date, fecha_registro: date,
    contacto: { bsonType: "object", properties: { correo: email, telefono: { bsonType: "string" } } },
    historial_consultas: { bsonType: "array", maxItems: 50, items: {
      bsonType: "object", required: ["consulta", "fecha"], properties: { consulta: str, respuesta: { bsonType: "string" }, fecha: date } } },
  } } });

crear("agentes", { $jsonSchema: {
  bsonType: "object", required: ["nombre", "email", "codigo", "sede"],
  properties: { nombre: str, email: email, codigo: str, sede: str } } });

crear("reservas", { $and: [
  { $jsonSchema: {
    bsonType: "object",
    required: ["usuario_id", "agente_id", "paquete_id", "paquete_nombre", "precio_pactado", "total", "fecha_reserva", "fecha_viaje", "estado", "pasajeros"],
    properties: {
      usuario_id: oid, agente_id: oid, paquete_id: oid, paquete_nombre: str, precio_pactado: num(0), total: num(0),
      fecha_reserva: date, fecha_viaje: date,
      estado: { enum: CONFIG.ESTADOS_RESERVA },
      pasajeros: { bsonType: "array", minItems: 1, items: { bsonType: "object", required: ["nombre", "documento"],
        properties: { nombre: str, documento: str, fecha_nacimiento: date } } },
      pagos: { bsonType: "array", items: { bsonType: "object", required: ["fecha", "monto", "metodo"],
        properties: { fecha: date, monto: { bsonType: ["int", "long", "double"], minimum: 0.01 },
          metodo: { enum: CONFIG.METODOS_PAGO } } } },
    } } },
  { $expr: { $lte: [{ $sum: "$pagos.monto" }, "$total"] } },      // suma de pagos <= total
  { $expr: { $gte: ["$fecha_viaje", "$fecha_reserva"] } },        // no se viaja antes de reservar
] });

crear("resenas", { $jsonSchema: {
  bsonType: "object", required: ["usuario_id", "destino_id", "fecha", "calificacion"],
  properties: { usuario_id: oid, destino_id: oid, fecha: date, calificacion: int(1, 5), comentario: { bsonType: "string", maxLength: 2000 } } } });

crear("incidentes", { $and: [
  { $jsonSchema: {
    bsonType: "object", required: ["reserva_id", "usuario_id", "tipo", "descripcion", "fecha_reporte", "prioridad", "estado"],
    properties: {
      reserva_id: oid, usuario_id: oid, tipo: str, descripcion: str, fecha_reporte: date,
      prioridad: { enum: ["baja", "media", "alta", "critica"] },
      estado: { enum: ["abierto", "resuelto"] },
      solucion: { bsonType: "object", required: ["agente_id", "descripcion", "fecha"],
        properties: { agente_id: oid, descripcion: str, fecha: date } },
    } } },
  // estado = resuelto  <=>  existe solucion
  { $or: [
    { estado: "resuelto", solucion: { $exists: true } },
    { estado: "abierto", solucion: { $exists: false } },
  ] },
] });

print("\nColecciones con validador:");
dbx.getCollectionInfos().filter((c) => c.options && c.options.validator).forEach((c) => print("  - " + c.name));
