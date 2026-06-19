from fastapi import APIRouter, Depends, Query, status

from app.api.deps import get_produto_service
from app.schemas.produto import ProdutoCreate, ProdutoResponse, ProdutoUpdate
from app.services.produto_service import ProdutoService

router = APIRouter(prefix="/produtos", tags=["Produtos"])


@router.get("", response_model=list[ProdutoResponse])
def listar_produtos(
    ativo: bool | None = Query(default=None, description="Filtra por produtos ativos ou inativos"),
    nome: str | None = Query(default=None, min_length=1, description="Busca parcial pelo nome"),
    service: ProdutoService = Depends(get_produto_service),
):
    return service.listar_produtos(ativo=ativo, nome=nome)


@router.post("", response_model=ProdutoResponse, status_code=status.HTTP_201_CREATED)
def criar_produto(
    produto: ProdutoCreate,
    service: ProdutoService = Depends(get_produto_service),
):
    return service.criar_produto(produto)


@router.get("/{produto_id}", response_model=ProdutoResponse)
def buscar_produto(
    produto_id: int,
    service: ProdutoService = Depends(get_produto_service),
):
    return service.buscar_produto(produto_id)


@router.put("/{produto_id}", response_model=ProdutoResponse)
def substituir_produto(
    produto_id: int,
    dados: ProdutoCreate,
    service: ProdutoService = Depends(get_produto_service),
):
    return service.substituir_produto(produto_id, dados)


@router.patch("/{produto_id}", response_model=ProdutoResponse)
def atualizar_produto(
    produto_id: int,
    dados: ProdutoUpdate,
    service: ProdutoService = Depends(get_produto_service),
):
    return service.atualizar_produto(produto_id, dados)


@router.delete("/{produto_id}", status_code=status.HTTP_204_NO_CONTENT)
def deletar_produto(
    produto_id: int,
    service: ProdutoService = Depends(get_produto_service),
):
    service.deletar_produto(produto_id)
