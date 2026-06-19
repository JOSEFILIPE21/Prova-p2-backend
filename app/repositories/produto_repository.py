from sqlalchemy.orm import Session

from app.models.produto import Produto


class ProdutoRepository:
    def __init__(self, db: Session):
        self.db = db

    def listar(self, *, ativo: bool | None = None, nome: str | None = None) -> list[Produto]:
        query = self.db.query(Produto)

        if ativo is not None:
            query = query.filter(Produto.ativo.is_(ativo))

        if nome:
            query = query.filter(Produto.nome.ilike(f"%{nome}%"))

        return query.order_by(Produto.id).all()

    def buscar_por_id(self, produto_id: int) -> Produto | None:
        return self.db.query(Produto).filter(Produto.id == produto_id).first()

    def criar(self, produto: Produto) -> Produto:
        self.db.add(produto)
        self.db.commit()
        self.db.refresh(produto)
        return produto

    def salvar(self, produto: Produto, dados: dict) -> Produto:
        for campo, valor in dados.items():
            setattr(produto, campo, valor)

        self.db.commit()
        self.db.refresh(produto)
        return produto

    def deletar(self, produto: Produto) -> None:
        self.db.delete(produto)
        self.db.commit()
