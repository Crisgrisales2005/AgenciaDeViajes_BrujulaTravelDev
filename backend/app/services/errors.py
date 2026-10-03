class BaseDeDatosNoDisponible(Exception):
    """MongoDB no está configurado o no responde."""


class RecursoNoEncontrado(Exception):
    """No hay un documento con el id pedido."""
