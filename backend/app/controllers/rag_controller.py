from fastapi import APIRouter

from app.models.rag import ConsultaRag, RespuestaRag
from app.services.rag import responder

router = APIRouter(prefix="/api", tags=["rag"])


@router.post("/rag", response_model=RespuestaRag)
async def rag(cuerpo: ConsultaRag) -> RespuestaRag:
    """Responde una pregunta usando solo los fragmentos de las guías."""
    return await responder(cuerpo)
