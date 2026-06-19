from sqlalchemy.orm import Session

from app.core.exceptions import ProdutoNaoEncontradoError
from app.models.produto import Produto
from app.repositories.produto_repository import ProdutoRepository
from app.schemas.produto import ProdutoCreate, ProdutoUpdate


class ProdutoService:
    def __init__(self, db: Session):
        self.repo = ProdutoRepository(db)

    def listar_produtos(self, *, ativo: bool | None = None, nome: str | None = None) -> list[Produto]:
        return self.repo.listar(ativo=ativo, nome=nome)

    def buscar_produto(self, produto_id: int) -> Produto:
        produto = self.repo.buscar_por_id(produto_id)
        if not produto:
            raise ProdutoNaoEncontradoError()
        return produto

    def criar_produto(self, dados: ProdutoCreate) -> Produto:
        return self.repo.criar(Produto(**dados.model_dump()))

    def atualizar_produto(self, produto_id: int, dados: ProdutoUpdate) -> Produto:
        produto = self.buscar_produto(produto_id)
        alteracoes = dados.model_dump(exclude_unset=True)

        if not alteracoes:
            return produto

        return self.repo.salvar(produto, alteracoes)

    def substituir_produto(self, produto_id: int, dados: ProdutoCreate) -> Produto:
        produto = self.buscar_produto(produto_id)
        return self.repo.salvar(produto, dados.model_dump())

    def deletar_produto(self, produto_id: int) -> None:
        produto = self.buscar_produto(produto_id)
        self.repo.deletar(produto)
