# API de Produtos — E-commerce

API REST para gerenciamento de produtos, desenvolvida com **FastAPI**, **SQLAlchemy** e testes automatizados com **Pytest** contra **PostgreSQL** em Docker.

> A estrutura de arquivos na raiz segue o enunciado da atividade. O código da aplicação está organizado no pacote `app/`, separando responsabilidades em camadas — padrão comum em projetos profissionais.

## Estrutura do projeto

```
.
├── main.py                  # Entry point (uvicorn main:app)
├── conftest.py              # Fixtures compartilhadas do Pytest
├── requirements.txt
├── docker-compose.yml
├── Dockerfile
├── pytest.ini
├── README.md
├── .env.example
├── .gitignore
├── alembic.ini
├── alembic/
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       └── 7a3f1c9b2e40_criar_tabela_produtos.py
├── app/
│   ├── config.py            # Configurações via Pydantic Settings
│   ├── database.py          # Engine, sessão e get_db
│   ├── main.py              # Factory create_app()
│   ├── core/
│   │   └── exceptions.py    # Exceções de domínio
│   ├── models/
│   │   └── produto.py       # Modelo SQLAlchemy
│   ├── schemas/
│   │   └── produto.py       # Schemas Pydantic
│   ├── repositories/
│   │   └── produto_repository.py  # Acesso ao banco
│   ├── services/
│   │   └── produto_service.py     # Regras de negócio
│   └── api/
│       ├── deps.py          # Injeção de dependências
│       └── routes/
│           └── produtos.py  # Endpoints HTTP
└── tests/
    ├── __init__.py
    └── test_produtos.py
```

## Arquitetura

```mermaid
flowchart TB
    Client[Cliente HTTP] --> Routes[api/routes]
    Routes --> Service[services]
    Service --> Repository[repositories]
    Repository --> DB[(PostgreSQL)]
    Routes --> Schemas[schemas Pydantic]
    Repository --> Models[models SQLAlchemy]
```

| Camada | Responsabilidade |
|--------|------------------|
| **Routes** | Recebe HTTP, valida entrada, devolve resposta |
| **Services** | Regras de negócio e orquestração |
| **Repositories** | Queries e persistência no banco |
| **Models / Schemas** | ORM e validação de dados |

## Pré-requisitos

- Python 3.12+
- Docker e Docker Compose

## Configuração

1. Copie as variáveis de ambiente:

```bash
copy .env.example .env
```

2. Crie e ative um ambiente virtual:

```bash
python -m venv venv
venv\Scripts\activate
```

3. Instale as dependências:

```bash
pip install -r requirements.txt
```

## Subir o banco de teste com Docker

```bash
docker-compose up -d db_test
```

Verifique se o container está saudável:

```bash
docker-compose ps
```

### Banco de desenvolvimento (opcional)

```bash
docker-compose up -d db
alembic upgrade head
uvicorn main:app --reload
```

Documentação interativa: [http://localhost:8000/docs](http://localhost:8000/docs)

## Migrations com Alembic

O schema do banco é versionado com **Alembic**. A migration inicial cria a tabela `produtos`.

### Aplicar migrations (desenvolvimento — porta 5434 no host)

> **Windows:** se você tem PostgreSQL instalado localmente, ele ocupa a porta 5432.
> Por isso o Docker expõe o banco de dev na **5434** (container continua na 5432 internamente).

```bash
docker-compose up -d db
alembic upgrade head
```

### Comandos úteis

```bash
# Ver histórico de migrations
alembic history --verbose

# Ver revision atual do banco
alembic current

# Reverter a última migration
alembic downgrade -1

# Gerar nova migration após alterar models
alembic revision --autogenerate -m "descricao da alteracao"
```

### Migration inicial

| Revision | Arquivo | Descrição |
|----------|---------|-----------|
| `7a3f1c9b2e40` | `criar_tabela_produtos` | Cria tabela `produtos` com id, nome, preco, estoque e ativo |

> **Nota:** os testes continuam usando `create_all` / `drop_all` na fixture, conforme exigido pela atividade. O Alembic é usado no ambiente de desenvolvimento e produção (Docker aplica `alembic upgrade head` antes de subir a API).

## Verificações antes de subir (pre-flight)

O projeto valida o ambiente **antes** de rodar migrations e subir a API.

### O que é verificado

| Momento | Verificação |
|---------|-------------|
| **Antes do Docker** | Docker rodando, `.env` presente, URLs válidas, portas em uso |
| **Depois do Docker** | Conexão real com PostgreSQL (`SELECT 1`) |
| **Ao iniciar a API** | Mesmas checagens de banco via `lifespan` do FastAPI |
| **`GET /health`** | API responde + banco conectado |

### Comandos

```powershell
# Só verificar ambiente (sem subir nada)
.\scripts\check.ps1

# Verificar ambiente + banco (com Docker já rodando)
venv\Scripts\python scripts\check_env.py all

# Fluxo completo: check → docker → migration → API
.\scripts\dev.ps1
```

Se algo estiver errado, o script **para e explica** o problema — em vez de falhar com erro cryptico depois.

## Executar os testes

```bash
docker-compose up -d db_test && pytest --cov=main --cov=app -v
```

## Endpoints

| Método | Rota | Status | Descrição |
|--------|------|--------|-----------|
| GET | `/health` | 200 | Health check do serviço |
| GET | `/produtos` | 200 | Lista produtos (filtros opcionais: `ativo`, `nome`) |
| POST | `/produtos` | 201 | Cria um novo produto |
| GET | `/produtos/{id}` | 200/404 | Busca produto por ID |
| PUT | `/produtos/{id}` | 200/404 | Substitui o produto por completo |
| PATCH | `/produtos/{id}` | 200/404 | Atualiza campos específicos do produto |
| DELETE | `/produtos/{id}` | 204/404 | Remove produto por ID |

### PUT vs PATCH

| Método | Uso | Body |
|--------|-----|------|
| **PUT** | Substituição total do recurso | Todos os campos obrigatórios |
| **PATCH** | Atualização parcial | Apenas os campos que deseja alterar |

### Filtros extras (diferencial)

```
GET /produtos?ativo=true
GET /produtos?nome=camiseta
```

## Isolamento entre testes

Cada teste roda em um banco limpo graças à fixture `client` em `conftest.py`:

1. **Setup:** `Base.metadata.create_all` recria as tabelas no PostgreSQL de teste (porta 5433).
2. **Override:** `app.dependency_overrides[get_db]` substitui a sessão de banco pela conexão de teste.
3. **Execução:** o `TestClient` executa requisições HTTP contra a API real.
4. **Teardown:** após o `yield`, `Base.metadata.drop_all` remove as tabelas e limpa os overrides.

Isso garante independência entre testes, independentemente da ordem de execução.

## O que diferencia este projeto

- **Arquitetura em camadas** (Route → Service → Repository) em vez de tudo no `main.py`
- **Pydantic Settings** para configuração tipada via `.env`
- **Exceções de domínio** (`ProdutoNaoEncontradoError`) separadas do HTTP
- **Filtros opcionais** na listagem (`ativo`, `nome`) sem quebrar os endpoints obrigatórios
- **Pre-flight checks** — validação de ambiente e banco antes de subir
- **CRUD completo** — Create, Read, Update (`PUT` + `PATCH`) e Delete
- **Alembic** — migrations versionadas do schema PostgreSQL
- **19 testes** cobrindo happy path, erros 404/422 e isolamento

## Modelo Produto

| Campo | Tipo | Descrição |
|-------|------|-----------|
| id | Integer | Chave primária (auto-incremento) |
| nome | String | Obrigatório, não vazio |
| preco | Float | Obrigatório, maior que zero |
| estoque | Integer | Padrão: 0 |
| ativo | Boolean | Padrão: True |
