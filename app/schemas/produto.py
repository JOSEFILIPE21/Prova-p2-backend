from pydantic import BaseModel, ConfigDict, Field


class ProdutoCreate(BaseModel):
    nome: str = Field(min_length=1)
    preco: float = Field(gt=0)
    estoque: int = Field(default=0, ge=0)
    ativo: bool = True


class ProdutoUpdate(BaseModel):
    nome: str | None = Field(default=None, min_length=1)
    preco: float | None = Field(default=None, gt=0)
    estoque: int | None = Field(default=None, ge=0)
    ativo: bool | None = None


class ProdutoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    preco: float
    estoque: int
    ativo: bool
