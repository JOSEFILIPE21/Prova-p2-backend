from fastapi import Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.produto_service import ProdutoService


def get_produto_service(db: Session = Depends(get_db)) -> ProdutoService:
    return ProdutoService(db)
