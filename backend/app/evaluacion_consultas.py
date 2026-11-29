from dataclasses import dataclass


@dataclass(frozen=True)
class GuiaEvaluacion:
    titulo: str
    destino: str
    etiquetas: tuple[str, ...]
    contenido: str
    larga: bool = False


@dataclass(frozen=True)
class ConsultaEvaluacion:
    pregunta: str
    guia: str


_CARTAGENA = (
    "Se recomienda recorrer el Centro Amurallado a primera hora para evitar el calor y las multitudes. "
    "El Castillo de San Felipe de Barajas ofrece una vista panorámica de toda la ciudad. "
    "Las murallas se recorren al atardecer, cuando la brisa del mar baja la temperatura. "
    "Getsemaní concentra la vida nocturna, con plazas llenas de música y comida local. "
    "Para llegar desde el aeropuerto conviene tomar un taxi autorizado o el bus que entra por la puerta principal. "
    "El centro histórico se camina con calzado cómodo y agua, sobre todo entre las once y las tres."
)


def _tayrona() -> str:
    """Una guía más larga que la ventana de 256 tokens, para que fixed-size pueda cortar un dato."""
    frases = [
        "El Parque Nacional Natural Tayrona queda al norte de Santa Marta y su playa más conocida es Cabo San Juan.",
        "La entrada a Cabo San Juan cuesta sesenta y ocho mil pesos para el visitante nacional y se paga en la caseta de Cañaveral.",
        "Para llegar a Cabo San Juan se camina dos horas desde Calabazo o se toma una lancha en Taganga hasta la bahía.",
        "El calor del sendero es fuerte al mediodía y conviene salir a primera hora con agua.",
        "El centro de atención al visitante queda en Cañaveral, no en la playa.",
    ]
    frases.extend(
        "El tramo "
        f"{numero} del sendero hacia Cabo San Juan cruza bosque seco, ofrece poca sombra "
        "y exige agua por el calor del mediodía."
        for numero in range(1, 41)
    )
    return " ".join(frases)


GUIAS: tuple[GuiaEvaluacion, ...] = (
    GuiaEvaluacion(
        "Guía esencial de Cartagena de Indias",
        "Cartagena de Indias",
        ("historia", "caribe"),
        _CARTAGENA,
    ),
    GuiaEvaluacion(
        "Playas de San Andrés",
        "San Andrés",
        ("playa", "caribe"),
        "En San Andrés la playa de Spratt Bight tiene el agua más clara al mediodía, frente al centro de la isla. "
        "El calor se siente menos dentro del agua que en la arena. "
        "Para llegar desde el aeropuerto se toma un taxi hasta el malecón. "
        "El centro de la isla queda junto a esa playa, pero la claridad del agua se ve mejor en Spratt Bight.",
    ),
    GuiaEvaluacion(
        "Cómo llegar al centro de Medellín",
        "Medellín",
        ("ciudad", "transporte"),
        "Desde el aeropuerto José María Córdova se llega al centro de Medellín en el bus que conecta con el metro. "
        "El metro deja en la estación Parque Berrío, en pleno centro. "
        "Un taxi directo también entra al centro, aunque el metro evita el calor de la fila al sol. "
        "Parque Berrío queda a dos cuadras de la Plaza Botero.",
    ),
    GuiaEvaluacion(
        "Museo del Oro en Bogotá",
        "Bogotá",
        ("museo", "ciudad"),
        "El Museo del Oro abre a las nueve de la mañana de martes a sábado, en el centro de Bogotá. "
        "El domingo abre a las diez y el lunes permanece cerrado. "
        "Para llegar desde el aeropuerto se toma el bus al centro y se camina desde la estación Museo del Oro. "
        "El calor del mediodía se nota menos en las salas del segundo piso.",
    ),
    GuiaEvaluacion(
        "Café en Salento",
        "Salento",
        ("cafe", "pueblo"),
        "El recorrido de café en Salento cuesta cuarenta y cinco mil pesos e incluye el beneficio en el valle. "
        "Para llegar al valle se toma un jeep desde la plaza principal del pueblo. "
        "El calor de la tarde baja bajo los guaduales. "
        "El centro del pueblo queda a veinte minutos en jeep del primer cafetal.",
    ),
    GuiaEvaluacion(
        "Qué llevar a la selva de Leticia",
        "Leticia",
        ("selva", "calor"),
        "En Leticia conviene llevar camisa de manga larga, repelente y dos litros de agua por el calor de la selva. "
        "El centro de la ciudad se recorre a primera hora. "
        "Para llegar desde el aeropuerto se camina o se toma un taxi hasta el malecón. "
        "La playa de la isla de los micos no sirve con ese calor, porque allí no hay sombra.",
    ),
    GuiaEvaluacion(
        "Entrada y camino a Cabo San Juan",
        "Parque Tayrona",
        ("playa", "parque"),
        _tayrona(),
        larga=True,
    ),
    GuiaEvaluacion(
        "Salsa de noche en Cali",
        "Cali",
        ("noche", "ciudad"),
        "En el centro de Cali la salsa de noche se baila en Zaperoco, junto a la plaza de San Antonio. "
        "Abre después de las nueve. "
        "Para llegar se camina desde el centro o se toma un taxi corto. "
        "El calor de la pista es parte de la noche. De día el centro se recorre a primera hora.",
    ),
    GuiaEvaluacion(
        "Plaza principal de Villa de Leyva",
        "Villa de Leyva",
        ("pueblo", "historia"),
        "La plaza principal de Villa de Leyva se llega a pie desde cualquier hospedaje del centro. "
        "Desde Tunja se toma un bus que deja en la entrada del pueblo y de ahí se camina cinco cuadras. "
        "El calor del mediodía en la plaza no tiene sombra. Conviene llegar a primera hora.",
    ),
    GuiaEvaluacion(
        "Playa de Santa Marta cuando hace calor",
        "Santa Marta",
        ("playa", "calor"),
        "Cuando hace calor en el centro histórico de Santa Marta conviene la playa de El Rodadero, con sombra al mediodía. "
        "El centro histórico se camina a primera hora. "
        "Para llegar a El Rodadero desde el centro se toma un bus o un taxi de quince minutos. "
        "La playa de Taganga queda más cerca, pero tiene menos sombra a esa hora.",
    ),
)


CONSULTAS: tuple[ConsultaEvaluacion, ...] = (
    ConsultaEvaluacion(
        "¿A qué hora conviene recorrer el centro amurallado de Cartagena para evitar el calor?",
        "Guía esencial de Cartagena de Indias",
    ),
    ConsultaEvaluacion(
        "¿En qué playa de San Andrés el agua es más clara al mediodía?",
        "Playas de San Andrés",
    ),
    ConsultaEvaluacion(
        "¿Cómo llego en metro al centro de Medellín desde el aeropuerto?",
        "Cómo llegar al centro de Medellín",
    ),
    ConsultaEvaluacion(
        "¿A qué hora abre el Museo del Oro en el centro de Bogotá?",
        "Museo del Oro en Bogotá",
    ),
    ConsultaEvaluacion(
        "¿Cuánto cuesta el recorrido de café en Salento y cómo se llega al valle?",
        "Café en Salento",
    ),
    ConsultaEvaluacion(
        "¿Qué debo llevar para el calor de la selva en Leticia?",
        "Qué llevar a la selva de Leticia",
    ),
    ConsultaEvaluacion(
        "¿Cuánto cuesta la entrada a Cabo San Juan del Parque Tayrona y cómo se llega?",
        "Entrada y camino a Cabo San Juan",
    ),
    ConsultaEvaluacion(
        "¿Dónde se baila salsa de noche en el centro de Cali?",
        "Salsa de noche en Cali",
    ),
    ConsultaEvaluacion(
        "¿Cómo se llega a la plaza principal de Villa de Leyva?",
        "Plaza principal de Villa de Leyva",
    ),
    ConsultaEvaluacion(
        "¿Qué playa de Santa Marta conviene cuando hace calor en el centro histórico?",
        "Playa de Santa Marta cuando hace calor",
    ),
)
