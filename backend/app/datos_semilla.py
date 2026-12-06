"""Datos base de prueba (HU-DAT-001). Los carga app/cargar_datos.py.

Las referencias se escriben con claves legibles (nombre del destino, código del agente,
documento del usuario, clave del paquete) y el cargador las cambia por ObjectId.
Las fechas son datetime porque los validadores exigen el tipo date de BSON.
"""

from datetime import datetime as dt

DESTINOS = [
    {
        "nombre": "Cartagena de Indias",
        "descripcion": "Ciudad amurallada del Caribe colombiano, con centro histórico colonial, playas e islas cercanas.",
        "ubicacion": {"pais": "Colombia", "region": "Caribe"},
    },
    {
        "nombre": "Santa Marta",
        "descripcion": "La ciudad más antigua de Colombia, entre el mar Caribe y la Sierra Nevada.",
        "ubicacion": {"pais": "Colombia", "region": "Caribe"},
    },
    {
        "nombre": "Parque Tayrona",
        "descripcion": "Parque natural con playas de arena blanca, selva húmeda y senderos arqueológicos.",
        "ubicacion": {"pais": "Colombia", "region": "Caribe"},
    },
    {
        "nombre": "San Andrés",
        "descripcion": "Isla del mar de los siete colores, con arrecifes, cayos y cultura raizal.",
        "ubicacion": {"pais": "Colombia", "region": "Insular"},
    },
    {
        "nombre": "Medellín",
        "descripcion": "Ciudad de la eterna primavera, conocida por su metro, sus parques y su transformación urbana.",
        "ubicacion": {"pais": "Colombia", "region": "Andina"},
    },
    {
        "nombre": "Salento",
        "descripcion": "Pueblo cafetero del Quindío, puerta de entrada al valle de Cocora y sus palmas de cera.",
        "ubicacion": {"pais": "Colombia", "region": "Andina"},
    },
    {
        "nombre": "Bogotá",
        "descripcion": "Capital del país, con museos, el barrio La Candelaria y vista desde Monserrate.",
        "ubicacion": {"pais": "Colombia", "region": "Andina"},
    },
    {
        "nombre": "Villa de Leyva",
        "descripcion": "Pueblo colonial de Boyacá con una de las plazas empedradas más grandes de América.",
        "ubicacion": {"pais": "Colombia", "region": "Andina"},
    },
    {
        "nombre": "Cali",
        "descripcion": "Capital mundial de la salsa, en el valle del río Cauca.",
        "ubicacion": {"pais": "Colombia", "region": "Andina"},
    },
    {
        "nombre": "Leticia",
        "descripcion": "Puerta de entrada a la selva amazónica, en la triple frontera con Brasil y Perú.",
        "ubicacion": {"pais": "Colombia", "region": "Amazonía"},
    },
    {
        "nombre": "Santuario de Las Lajas",
        "descripcion": "Basílica neogótica levantada sobre el cañón del río Guáitara, en Ipiales (Nariño), cerca de la frontera con Ecuador.",
        "ubicacion": {"pais": "Colombia", "region": "Andina"},
    },
]

PROVEEDORES = [
    {
        "nombre": "Aerolínea Cóndor Andino",
        "tipo": "aerolinea",
        "contacto": {"correo": "reservas@condorandino.example", "telefono": "+57 601 555 0101"},
    },
    {
        "nombre": "Transportes La Sabana",
        "tipo": "transporte_terrestre",
        "contacto": {"correo": "viajes@lasabana.example", "telefono": "+57 604 555 0202"},
    },
    {
        "nombre": "Operador Turístico Mar Caribe",
        "tipo": "operador_turistico",
        "contacto": {"correo": "contacto@marcaribe.example", "telefono": "+57 605 555 0303"},
    },
]

HOTELES = [
    {
        "nombre": "Hotel Murallas del Mar",
        "destino": "Cartagena de Indias",
        "direccion": "Calle del Arsenal 10-25, Getsemaní",
        "estrellas": 4,
        "habitaciones": [
            {"tipo": "doble", "capacidad": 2, "precio_noche": 380000},
            {"tipo": "familiar", "capacidad": 4, "precio_noche": 620000},
        ],
    },
    {
        "nombre": "Hotel Sierra y Mar",
        "destino": "Santa Marta",
        "direccion": "Carrera 1 # 18-40, El Rodadero",
        "estrellas": 3,
        "habitaciones": [
            {"tipo": "sencilla", "capacidad": 1, "precio_noche": 190000},
            {"tipo": "doble", "capacidad": 2, "precio_noche": 260000},
        ],
    },
    {
        "nombre": "Posada Coral Azul",
        "destino": "San Andrés",
        "direccion": "Avenida Colombia, sector Spratt Bight",
        "estrellas": 3,
        "habitaciones": [{"tipo": "doble", "capacidad": 2, "precio_noche": 310000}],
    },
    {
        "nombre": "Hotel Eterna Primavera",
        "destino": "Medellín",
        "direccion": "Carrera 37 # 8A-30, El Poblado",
        "estrellas": 4,
        "habitaciones": [
            {"tipo": "doble", "capacidad": 2, "precio_noche": 290000},
            {"tipo": "suite", "capacidad": 3, "precio_noche": 450000},
        ],
    },
    {
        "nombre": "Finca Hotel Valle de Cocora",
        "destino": "Salento",
        "direccion": "Vereda Cocora, kilómetro 5",
        "estrellas": 3,
        "habitaciones": [{"tipo": "cabaña", "capacidad": 4, "precio_noche": 340000}],
    },
    {
        "nombre": "Hotel La Candelaria",
        "destino": "Bogotá",
        "direccion": "Calle 11 # 2-50, La Candelaria",
        "estrellas": 4,
        "habitaciones": [{"tipo": "doble", "capacidad": 2, "precio_noche": 270000}],
    },
]

AGENTES = [
    {"codigo": "AG-001", "nombre": "Marcela Ríos", "email": "marcela.rios@brujulatravel.example", "sede": "Bogotá"},
    {"codigo": "AG-002", "nombre": "Andrés Cardona", "email": "andres.cardona@brujulatravel.example", "sede": "Medellín"},
    {"codigo": "AG-003", "nombre": "Valentina Ortiz", "email": "valentina.ortiz@brujulatravel.example", "sede": "Cartagena"},
]

# El primero es el usuario de demostración que ya usa la interfaz: se conserva su historial.
USUARIOS = [
    {"documento": "CC-1000000001", "nombre": "Cliente de la agencia", "fecha_registro": dt(2026, 11, 29)},
    {
        "documento": "CC-1000000002",
        "nombre": "Laura Gómez",
        "fecha_nacimiento": dt(1994, 5, 17),
        "fecha_registro": dt(2026, 6, 2),
        "contacto": {"correo": "laura.gomez@correo.example", "telefono": "+57 300 555 1002"},
    },
    {
        "documento": "CC-1000000003",
        "nombre": "Carlos Ruiz",
        "fecha_nacimiento": dt(1988, 11, 3),
        "fecha_registro": dt(2026, 5, 20),
        "contacto": {"correo": "carlos.ruiz@correo.example", "telefono": "+57 300 555 1003"},
    },
    {
        "documento": "CC-1000000004",
        "nombre": "Ana Martínez",
        "fecha_nacimiento": dt(1999, 2, 25),
        "fecha_registro": dt(2026, 4, 11),
        "contacto": {"correo": "ana.martinez@correo.example"},
    },
    {
        "documento": "CC-1000000005",
        "nombre": "Jorge Pérez",
        "fecha_nacimiento": dt(1979, 8, 9),
        "fecha_registro": dt(2026, 9, 30),
        "contacto": {"telefono": "+57 300 555 1005"},
    },
]


def _dia(titulo: str, *actividades: tuple[str, str, str]) -> dict:
    return {
        "titulo": titulo,
        "actividades": [{"hora": h, "nombre": n, "descripcion": d} for h, n, d in actividades],
    }


# "capacidad" no se guarda: el cargador calcula cupos = capacidad - pasajeros de reservas no canceladas.
# El día 1 de Cartagena tiene las actividades desordenadas a propósito: la API las ordena por hora.
PAQUETES = [
    {
        "clave": "cartagena-colonial",
        "nombre": "Cartagena Colonial",
        "descripcion": "Cuatro días entre murallas, plazas coloniales e islas del Rosario.",
        "duracion": 4,
        "precio": 1850000,
        "capacidad": 20,
        "fecha_viaje": dt(2027, 2, 12),
        "destinos": ["Cartagena de Indias"],
        "hoteles": ["Hotel Murallas del Mar"],
        "itinerario": [
            _dia(
                "Llegada y ciudad amurallada",
                ("15:00", "Recorrido por la ciudad amurallada", "Caminata guiada por el centro histórico."),
                ("09:30", "Llegada y registro en el hotel", "Traslado desde el aeropuerto."),
                ("19:30", "Cena en Getsemaní", "Cocina caribeña en el barrio Getsemaní."),
            ),
            _dia(
                "Castillo de San Felipe",
                ("08:00", "Castillo de San Felipe de Barajas", "Visita guiada a la fortaleza."),
                ("14:00", "Museo del Oro Zenú", "Orfebrería precolombina."),
            ),
            _dia(
                "Islas del Rosario",
                ("07:30", "Lancha a las islas del Rosario", "Día de playa y careteo."),
                ("17:00", "Regreso al muelle", "Llegada a la bahía de Cartagena."),
            ),
            _dia("Regreso", ("10:00", "Salida al aeropuerto", "Traslado y vuelo de regreso.")),
        ],
        "transportes": [
            {"tipo": "aereo", "lugar_origen": "Bogotá", "lugar_destino": "Cartagena de Indias", "proveedor": "Aerolínea Cóndor Andino"},
            {"tipo": "aereo", "lugar_origen": "Cartagena de Indias", "lugar_destino": "Bogotá", "proveedor": "Aerolínea Cóndor Andino"},
        ],
    },
    {
        "clave": "caribe-natural",
        "nombre": "Caribe Natural: Santa Marta y Tayrona",
        "descripcion": "Playas, selva y la Sierra Nevada en cinco días.",
        "duracion": 5,
        "precio": 2400000,
        "capacidad": 16,
        "fecha_viaje": dt(2027, 3, 5),
        "destinos": ["Santa Marta", "Parque Tayrona"],
        "hoteles": ["Hotel Sierra y Mar"],
        "itinerario": [
            _dia("Llegada a Santa Marta", ("11:00", "Registro en el hotel", "Tarde libre en El Rodadero.")),
            _dia("Centro histórico", ("09:00", "Quinta de San Pedro Alejandrino", "Visita histórica.")),
            _dia(
                "Parque Tayrona",
                ("06:30", "Salida al parque", "Traslado terrestre a la entrada de El Zaino."),
                ("10:00", "Caminata a Cabo San Juan", "Sendero entre selva y playa."),
            ),
            _dia("Taganga", ("09:00", "Buceo en Taganga", "Inmersión guiada para principiantes.")),
            _dia("Regreso", ("12:00", "Salida al aeropuerto", "Vuelo de regreso.")),
        ],
        "transportes": [
            {"tipo": "aereo", "lugar_origen": "Bogotá", "lugar_destino": "Santa Marta", "proveedor": "Aerolínea Cóndor Andino"},
            {"tipo": "terrestre", "lugar_origen": "Santa Marta", "lugar_destino": "Parque Tayrona", "proveedor": "Operador Turístico Mar Caribe"},
            {"tipo": "aereo", "lugar_origen": "Santa Marta", "lugar_destino": "Bogotá", "proveedor": "Aerolínea Cóndor Andino"},
        ],
    },
    {
        "clave": "san-andres",
        "nombre": "San Andrés Mar de Siete Colores",
        "descripcion": "Tres días de playa, cayos y arrecifes.",
        "duracion": 3,
        "precio": 1650000,
        "capacidad": 12,
        "fecha_viaje": dt(2027, 1, 22),
        "destinos": ["San Andrés"],
        "hoteles": ["Posada Coral Azul"],
        "itinerario": [
            _dia("Llegada", ("13:00", "Vuelta a la isla", "Recorrido en bus por la carretera circunvalar.")),
            _dia(
                "Cayos",
                ("08:30", "Johnny Cay", "Lancha al cayo y tarde de playa."),
                ("15:00", "Acuario natural", "Careteo con rayas y peces de colores."),
            ),
            _dia("Regreso", ("11:00", "Salida al aeropuerto", "Vuelo de regreso.")),
        ],
        "transportes": [
            {"tipo": "aereo", "lugar_origen": "Bogotá", "lugar_destino": "San Andrés", "proveedor": "Aerolínea Cóndor Andino"},
            {"tipo": "maritimo", "lugar_origen": "San Andrés", "lugar_destino": "Johnny Cay", "proveedor": "Operador Turístico Mar Caribe"},
            {"tipo": "aereo", "lugar_origen": "San Andrés", "lugar_destino": "Bogotá", "proveedor": "Aerolínea Cóndor Andino"},
        ],
    },
    {
        "clave": "eje-cafetero",
        "nombre": "Eje Cafetero y Medellín",
        "descripcion": "Seis días entre la ciudad de la eterna primavera y el paisaje cultural cafetero.",
        "duracion": 6,
        "precio": 2950000,
        "capacidad": 14,
        "fecha_viaje": dt(2027, 4, 9),
        "destinos": ["Medellín", "Salento"],
        "hoteles": ["Hotel Eterna Primavera", "Finca Hotel Valle de Cocora"],
        "itinerario": [
            _dia("Llegada a Medellín", ("16:00", "Metrocable y Parque Arví", "Vista panorámica del valle de Aburrá.")),
            _dia("Comuna 13", ("09:00", "Recorrido por la Comuna 13", "Grafitis y escaleras eléctricas.")),
            _dia("Guatapé", ("07:00", "Piedra del Peñol", "Subida de 740 escalones y paseo en lancha.")),
            _dia("Viaje a Salento", ("08:00", "Traslado a Salento", "Viaje por carretera al Quindío.")),
            _dia(
                "Valle de Cocora",
                ("07:30", "Caminata por el valle de Cocora", "Palmas de cera y bosque de niebla."),
                ("15:00", "Finca cafetera", "Proceso del café de la semilla a la taza."),
            ),
            _dia("Regreso", ("09:00", "Traslado a Medellín", "Conexión con el vuelo de regreso.")),
        ],
        "transportes": [
            {"tipo": "aereo", "lugar_origen": "Bogotá", "lugar_destino": "Medellín", "proveedor": "Aerolínea Cóndor Andino"},
            {"tipo": "terrestre", "lugar_origen": "Medellín", "lugar_destino": "Salento", "proveedor": "Transportes La Sabana"},
            {"tipo": "terrestre", "lugar_origen": "Salento", "lugar_destino": "Medellín", "proveedor": "Transportes La Sabana"},
            {"tipo": "aereo", "lugar_origen": "Medellín", "lugar_destino": "Bogotá", "proveedor": "Aerolínea Cóndor Andino"},
        ],
    },
    {
        "clave": "bogota-express",
        "nombre": "Bogotá Express",
        "descripcion": "Un día por La Candelaria, el Museo del Oro y Monserrate.",
        "duracion": 1,
        "precio": 320000,
        "capacidad": 4,  # la reserva de Jorge la llena: queda con 0 cupos
        "fecha_viaje": dt(2027, 1, 15),
        "destinos": ["Bogotá"],
        "hoteles": [],
        "itinerario": [
            _dia(
                "Bogotá en un día",
                ("08:00", "Museo del Oro", "Colección de orfebrería prehispánica."),
                ("11:00", "La Candelaria", "Plaza de Bolívar y calles coloniales."),
                ("16:00", "Monserrate", "Subida en teleférico al atardecer."),
            ),
        ],
        "transportes": [
            {"tipo": "terrestre", "lugar_origen": "Hotel del viajero", "lugar_destino": "La Candelaria", "proveedor": "Transportes La Sabana"},
        ],
    },
]


def _pasajeros(*personas: tuple[str, str]) -> list[dict]:
    return [{"nombre": nombre, "documento": documento} for nombre, documento in personas]


# Precio pactado y total los calcula el cargador desde el paquete: total = precio x pasajeros.
RESERVAS = [
    {
        "clave": "r1",
        "usuario": "CC-1000000002",
        "agente": "AG-001",
        "paquete": "cartagena-colonial",
        "fecha_reserva": dt(2026, 11, 10, 10, 15),
        "estado": "confirmada",
        "pasajeros": _pasajeros(("Laura Gómez", "CC-1000000002"), ("Mateo Gómez", "TI-1100000021")),
        "pagos": [{"fecha": dt(2026, 11, 10, 10, 20), "monto": 1850000, "metodo": "tarjeta"}],
    },
    {
        "clave": "r2",
        "usuario": "CC-1000000003",
        "agente": "AG-002",
        "paquete": "eje-cafetero",
        "fecha_reserva": dt(2026, 11, 12, 16, 0),
        "estado": "pagada",
        "pasajeros": _pasajeros(("Carlos Ruiz", "CC-1000000003")),
        "pagos": [{"fecha": dt(2026, 11, 12, 16, 5), "monto": 2950000, "metodo": "transferencia"}],
    },
    {
        "clave": "r3",
        "usuario": "CC-1000000001",
        "agente": "AG-001",
        "paquete": "san-andres",
        "fecha_reserva": dt(2026, 11, 15, 9, 40),
        "estado": "pendiente",
        "pasajeros": _pasajeros(("Cliente de la agencia", "CC-1000000001"), ("Acompañante", "CC-1000000099")),
        "pagos": [],
    },
    {
        "clave": "r4",
        "usuario": "CC-1000000004",
        "agente": "AG-003",
        "paquete": "caribe-natural",
        "fecha_reserva": dt(2026, 11, 18, 11, 30),
        "estado": "pagada",
        "pasajeros": _pasajeros(
            ("Ana Martínez", "CC-1000000004"), ("Sofía Martínez", "CC-1000000041"), ("Luis Martínez", "CC-1000000042")
        ),
        "pagos": [
            {"fecha": dt(2026, 11, 18, 11, 35), "monto": 1000000, "metodo": "pse"},
            {"fecha": dt(2026, 11, 25, 15, 0), "monto": 6200000, "metodo": "tarjeta"},
        ],
    },
    {
        "clave": "r5",
        "usuario": "CC-1000000005",
        "agente": "AG-002",
        "paquete": "bogota-express",
        "fecha_reserva": dt(2026, 11, 20, 8, 0),
        "estado": "confirmada",
        "pasajeros": _pasajeros(
            ("Jorge Pérez", "CC-1000000005"),
            ("Marta Pérez", "CC-1000000051"),
            ("Daniel Pérez", "TI-1100000052"),
            ("Elena Pérez", "TI-1100000053"),
        ),
        "pagos": [{"fecha": dt(2026, 11, 20, 8, 10), "monto": 640000, "metodo": "efectivo"}],
    },
    {
        "clave": "r6",
        "usuario": "CC-1000000002",
        "agente": "AG-003",
        "paquete": "eje-cafetero",
        "fecha_reserva": dt(2026, 11, 25, 14, 0),
        "estado": "cancelada",  # conserva pasajeros y pagos, pero no ocupa cupos
        "pasajeros": _pasajeros(("Laura Gómez", "CC-1000000002"), ("Pedro Gómez", "CC-1000000022")),
        "pagos": [{"fecha": dt(2026, 11, 25, 14, 5), "monto": 500000, "metodo": "tarjeta"}],
    },
    {
        "clave": "r7",
        "usuario": "CC-1000000003",
        "agente": "AG-001",
        "paquete": "cartagena-colonial",
        "fecha_reserva": dt(2026, 8, 1, 10, 0),
        "fecha_viaje": dt(2026, 9, 10),  # salida anterior del mismo paquete
        "estado": "completada",
        "pasajeros": _pasajeros(("Carlos Ruiz", "CC-1000000003"), ("Paula Ruiz", "CC-1000000031")),
        "pagos": [{"fecha": dt(2026, 8, 1, 10, 5), "monto": 3700000, "metodo": "transferencia"}],
    },
    {
        "clave": "r8",
        "usuario": "CC-1000000001",
        "agente": "AG-002",
        "paquete": "caribe-natural",
        "fecha_reserva": dt(2026, 12, 1, 17, 45),
        "estado": "confirmada",
        "pasajeros": _pasajeros(("Cliente de la agencia", "CC-1000000001")),
        "pagos": [{"fecha": dt(2026, 12, 1, 17, 50), "monto": 1200000, "metodo": "transferencia"}],
    },
    {
        "clave": "r9",
        "usuario": "CC-1000000004",
        "agente": "AG-001",
        "paquete": "san-andres",
        "fecha_reserva": dt(2026, 7, 3, 12, 0),
        "fecha_viaje": dt(2026, 8, 14),
        "estado": "completada",
        "pasajeros": _pasajeros(("Ana Martínez", "CC-1000000004"), ("Camilo Rojas", "CC-1000000043")),
        "pagos": [{"fecha": dt(2026, 7, 3, 12, 10), "monto": 3300000, "metodo": "pse"}],
    },
]

RESENAS = [
    {"usuario": "CC-1000000002", "destino": "Cartagena de Indias", "fecha": dt(2026, 9, 20, 18, 0), "calificacion": 5,
     "comentario": "La ciudad amurallada de noche es preciosa. El hotel quedaba a pocos pasos de todo."},
    {"usuario": "CC-1000000003", "destino": "Cartagena de Indias", "fecha": dt(2026, 9, 15, 9, 30), "calificacion": 4,
     "comentario": "Muy buen itinerario; el calor al mediodía es fuerte, conviene salir temprano."},
    {"usuario": "CC-1000000005", "destino": "Cartagena de Indias", "fecha": dt(2026, 10, 2, 20, 10), "calificacion": 4,
     "comentario": "Las islas del Rosario valen la pena. La comida en Getsemaní, excelente."},
    {"usuario": "CC-1000000004", "destino": "San Andrés", "fecha": dt(2026, 8, 20, 12, 0), "calificacion": 5,
     "comentario": "El agua es tan clara como en las fotos. Johnny Cay es imperdible."},
    {"usuario": "CC-1000000001", "destino": "San Andrés", "fecha": dt(2026, 10, 11, 16, 45), "calificacion": 4,
     "comentario": "Hermosa isla, aunque el centro es algo ruidoso."},
    {"usuario": "CC-1000000005", "destino": "Bogotá", "fecha": dt(2026, 10, 25, 19, 0), "calificacion": 3,
     "comentario": "El Museo del Oro es fantástico, pero el tráfico hizo el día muy largo."},
    {"usuario": "CC-1000000003", "destino": "Salento", "fecha": dt(2026, 7, 8, 8, 20), "calificacion": 5,
     "comentario": "El valle de Cocora al amanecer es de lo mejor que he visto en Colombia."},
    {"usuario": "CC-1000000004", "destino": "Santa Marta", "fecha": dt(2026, 6, 30, 21, 15), "calificacion": 4,
     "comentario": "Buena base para ir al Tayrona y a Taganga."},
    {"usuario": "CC-1000000002", "destino": "Medellín", "fecha": dt(2026, 11, 2, 10, 0), "calificacion": 4,
     "comentario": "La Comuna 13 con guía local fue lo mejor del viaje."},
    {"usuario": "CC-1000000004", "destino": "Parque Tayrona", "fecha": dt(2026, 7, 1, 17, 30), "calificacion": 5,
     "comentario": "La caminata a Cabo San Juan es exigente pero la playa lo compensa."},
    {"usuario": "CC-1000000001", "destino": "Medellín", "fecha": dt(2026, 11, 20, 13, 5), "calificacion": 3,
     "comentario": "Bonita ciudad; el clima cambió mucho y se cancelaron actividades al aire libre."},
]

INCIDENTES = [
    {
        "reserva": "r7",
        "tipo": "alojamiento",
        "descripcion": "La habitación asignada no correspondía a la reservada.",
        "fecha_reporte": dt(2026, 9, 11, 22, 0),
        "prioridad": "media",
        "solucion": {
            "agente": "AG-001",
            "descripcion": "Se cambió a la habitación reservada y se ofreció una cena de cortesía.",
            "fecha": dt(2026, 9, 12, 9, 30),
        },
    },
    {
        "reserva": "r9",
        "tipo": "transporte",
        "descripcion": "El traslado al aeropuerto llegó con 40 minutos de retraso.",
        "fecha_reporte": dt(2026, 8, 16, 7, 10),
        "prioridad": "alta",
        "solucion": {
            "agente": "AG-002",
            "descripcion": "Se reembolsó el valor del traslado y se cambió de proveedor en la ruta.",
            "fecha": dt(2026, 8, 18, 15, 0),
        },
    },
    {
        "reserva": "r2",
        "tipo": "itinerario",
        "descripcion": "Solicita cambiar el orden de las actividades del día 3.",
        "fecha_reporte": dt(2026, 11, 20, 11, 0),
        "prioridad": "baja",
        "solucion": {
            "agente": "AG-003",
            "descripcion": "Se movió la visita a Guatapé al día 2 sin costo adicional.",
            "fecha": dt(2026, 11, 21, 10, 0),
        },
    },
    {
        "reserva": "r1",
        "tipo": "pago",
        "descripcion": "El pago con tarjeta aparece duplicado en el extracto bancario.",
        "fecha_reporte": dt(2026, 11, 12, 18, 30),
        "prioridad": "alta",
        "solucion": None,  # abierto
    },
    # Los dos siguientes son del usuario de demostración, para que la interfaz muestre ambos estados.
    {
        "reserva": "r3",
        "tipo": "pago",
        "descripcion": "El enlace de pago PSE expiró antes de completar la transacción.",
        "fecha_reporte": dt(2026, 11, 16, 8, 45),
        "prioridad": "media",
        "solucion": None,  # abierto
    },
    {
        "reserva": "r8",
        "tipo": "documentacion",
        "descripcion": "Pregunta qué documentos necesita para entrar al Parque Tayrona.",
        "fecha_reporte": dt(2026, 12, 2, 10, 0),
        "prioridad": "baja",
        "solucion": {
            "agente": "AG-002",
            "descripcion": "Se enviaron por correo los requisitos de ingreso y el horario del parque.",
            "fecha": dt(2026, 12, 2, 15, 30),
        },
    },
]
