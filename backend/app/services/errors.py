class BaseDeDatosNoDisponible(Exception):
    """MongoDB no está configurado o no responde."""


class RecursoNoEncontrado(Exception):
    """No hay un documento con el id pedido."""


class IdentificadorInvalido(Exception):
    """El identificador no es un ObjectId válido."""


class ConsultaInvalida(Exception):
    """La consulta de búsqueda no cumple el contrato."""


class ProveedorNoDisponible(Exception):
    """El modelo de lenguaje no está configurado o no responde."""
