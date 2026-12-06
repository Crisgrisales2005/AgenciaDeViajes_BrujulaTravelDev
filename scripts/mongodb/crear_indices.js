// Crea los índices normales (no vectoriales) que usan las consultas del backend.
// Es re-ejecutable: createIndex con el mismo nombre y la misma definición no hace nada.
// Los índices vectoriales están en crear_indices_vectoriales.js y el de texto de guías lo crea el backend.
//
// Uso (desde la raíz del repo, con las mismas variables que el backend):
//   MONGO_DB_NAME=brujula_travel mongosh "$MONGO_URI" --file scripts/mongodb/crear_indices.js
// En PowerShell:
//   $env:MONGO_DB_NAME = "brujula_travel"; mongosh "<MONGO_URI>" --file scripts/mongodb/crear_indices.js

const dbx = db.getSiblingDB(process.env.MONGO_DB_NAME || "brujula_travel");
print(`Base de datos: ${dbx.getName()}`);

// Cada índice indica la consulta (HU) que lo necesita. Las consultas con índice parcial
// deben incluir en su filtro la misma condición del índice para poder usarlo.
const INDICES = [
  // Claves naturales: evitan duplicados y sirven al cargador de datos (HU-DAT-001).
  { coleccion: "destinos", clave: { nombre: 1 }, opciones: { name: "uq_destinos_nombre", unique: true },
    uso: "HU-CAT-001 listado ordenado por nombre" },
  { coleccion: "usuarios", clave: { documento: 1 }, opciones: { name: "uq_usuarios_documento", unique: true },
    uso: "un usuario por documento" },
  { coleccion: "agentes", clave: { codigo: 1 }, opciones: { name: "uq_agentes_codigo", unique: true },
    uso: "HU-RES-002 código del agente" },

  // Consultas por usuario, destino o agente, de lo más reciente a lo más antiguo.
  { coleccion: "reservas", clave: { usuario_id: 1, fecha_reserva: -1 }, opciones: { name: "idx_reservas_usuario_fecha" },
    uso: "HU-CAT-003 reservas de un usuario" },
  { coleccion: "reservas", clave: { fecha_reserva: -1 }, opciones: { name: "idx_reservas_fecha" },
    uso: "HU-CAT-003 GET /api/reservas y HU-RES-002 rango de fechas" },
  { coleccion: "reservas", clave: { agente_id: 1, fecha_reserva: -1 }, opciones: { name: "idx_reservas_agente_fecha" },
    uso: "HU-RES-002 $lookup de agentes a sus reservas" },
  { coleccion: "resenas", clave: { destino_id: 1, fecha: -1 }, opciones: { name: "idx_resenas_destino_fecha" },
    uso: "HU-RES-001 reseñas de un destino" },
  { coleccion: "incidentes", clave: { usuario_id: 1, fecha_reporte: -1 }, opciones: { name: "idx_incidentes_usuario_fecha" },
    uso: "HU-RES-004 incidentes de un usuario" },

  // Índices parciales: solo indexan los documentos que la consulta puede devolver.
  { coleccion: "incidentes", clave: { "solucion.agente_id": 1, "solucion.fecha": -1 },
    opciones: { name: "idx_incidentes_soluciones_agente", partialFilterExpression: { estado: "resuelto" } },
    uso: "HU-RES-005 soluciones de un agente (filtro incluye estado: 'resuelto')" },
  { coleccion: "incidentes", clave: { prioridad: 1, fecha_reporte: 1 },
    opciones: { name: "idx_incidentes_abiertos", partialFilterExpression: { estado: "abierto" } },
    uso: "cola de incidentes abiertos por prioridad" },
  { coleccion: "destinos", clave: { calificacion_promedio: -1, total_resenas: -1, nombre: 1 },
    opciones: { name: "idx_destinos_ranking", partialFilterExpression: { total_resenas: { $gte: 1 } } },
    uso: "HU-RES-003 destinos mejor calificados (filtro incluye total_resenas >= 1)" },
  { coleccion: "paquetes", clave: { fecha_viaje: 1 },
    opciones: { name: "idx_paquetes_con_cupos", partialFilterExpression: { cupos: { $gt: 0 } } },
    uso: "paquetes con cupos disponibles por fecha de viaje" },

  // Copias de nombres: la sincronización actualiza con updateMany por estas referencias (HU-DAT-003).
  { coleccion: "guias", clave: { destino_id: 1 }, opciones: { name: "idx_guias_destino" },
    uso: "HU-DAT-003 nombre del destino copiado en guías" },
  { coleccion: "paquetes", clave: { "destinos.destino_id": 1 }, opciones: { name: "idx_paquetes_destino" },
    uso: "HU-DAT-003 nombre del destino copiado en paquetes" },
  { coleccion: "paquetes", clave: { "hoteles.hotel_id": 1 }, opciones: { name: "idx_paquetes_hotel" },
    uso: "HU-DAT-003 nombre del hotel copiado en paquetes" },
  { coleccion: "hoteles", clave: { destino_id: 1 }, opciones: { name: "idx_hoteles_destino" },
    uso: "hoteles de un destino y HU-DAT-004 auditoría" },
];

let errores = 0;
for (const { coleccion, clave, opciones, uso } of INDICES) {
  try {
    dbx.getCollection(coleccion).createIndex(clave, opciones);
    print(`✓ ${coleccion}.${opciones.name}  (${uso})`);
  } catch (error) {
    errores += 1;
    print(`✗ ${coleccion}.${opciones.name}: ${error.message}`);
  }
}

print(errores === 0 ? `\n${INDICES.length} índices listos.` : `\n${errores} índice(s) con error.`);
if (errores > 0) quit(1);
