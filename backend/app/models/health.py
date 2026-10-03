from pydantic import BaseModel, Field


class Health(BaseModel):
    status: str = Field(examples=["ok"])
    entorno: str = Field(examples=["development"])
    base_de_datos: str = Field(examples=["conectada"])
