# Sistema Raízes do Nordeste — API Back-End (MVP)
# Karen O. S. S. - RU 4708055

API REST desenvolvida em Python com FastAPI e SQLAlchemy (persistência real em SQLite) para a rede de lanchonetes Raízes do Nordeste, cobrindo pedidos, pagamento mock, atualização de status, catálogo e estoque por unidade, autenticação JWT, controle de acesso por perfil e unidade, padrão de erro JSON e logs de auditoria (`X-Request-ID`).

## Links e Evidências

- **Repositório Público:** https://github.com/sbllkrn/raizes-do-nordeste-api
- **URL do Swagger Local:** http://127.0.0.1:8000/docs
- **Rotas do Swagger / OpenAPI:** `/docs` (Swagger UI) e `/openapi.json` (especificação OpenAPI)
- **Coleção Postman:** `postman_collection.json` (na raiz do repositório)

## Requisitos

- **Linguagem e versão:** Python 3.13+ (testado com Python 3.13.6)
- **Banco de dados:** SQLite via SQLAlchemy (`raizes_do_nordeste.db`, criado automaticamente na inicialização da aplicação)
- **Dependências principais:** listadas em `requirements.txt` (FastAPI, Uvicorn, SQLAlchemy, Pydantic, BCrypt, PyJWT, Pytest, HTTPX/TestClient)

## Configuração de Variáveis de Ambiente (`.env.example`)

1. Copie o arquivo de exemplo `.env.example` para `.env`:
   copy .env.example .env
   *(No PowerShell: `Copy-Item .env.example .env`)*
2. Abra o `.env` e ajuste os valores conforme o ambiente local (por exemplo, chave JWT, URL do banco SQLite ou nome da aplicação, caso necessário). Se não criar o `.env`, a aplicação usa os valores padrão configurados no projeto.

## Instalação das Dependências

1. Crie e ative o ambiente virtual na raiz do projeto (`raizes_do_nordeste_api`):
   python -m venv .venv
   .venv\Scripts\activate

2. Instale as dependências do projeto:
   pip install -r requirements.txt

## Criação do Banco, Migrations e Seed

- O projeto não utiliza scripts manuais de migration do Alembic: na inicialização da API (`lifespan` em `app/main.py`), o SQLAlchemy executa `Base.metadata.create_all(bind=engine)` para criar as tabelas automaticamente no SQLite (`raizes_do_nordeste.db`).
- Em seguida, `seed_database(db)` (`app/infrastructure/seed.py`) popula automaticamente os dados iniciais (unidades, produtos, estoque inicial e usuários de teste), sem duplicar registros se já existirem.

### Usuários Iniciais (`seed.py`)

- **Cliente:** `karen@raizesdonordeste.com.br` / `SenhaSegura@123` (perfil `CLIENTE`, saldo inicial de 50 pontos)
- **Gerente:** `gerente@raizesdonordeste.com.br` / `Gerente@123` (perfil `GERENTE`, vinculado à unidade `1`)
- **Administrador:** `admin@raizesdonordeste.com.br` / `Admin@123` (perfil `ADMIN`)

## Como Iniciar a API

Com o `.venv` ativado na raiz do projeto, execute:

uvicorn app.main:app --reload

A API ficará disponível em `http://127.0.0.1:8000`.

## Como Acessar a Documentação (Swagger / OpenAPI)

Com o servidor `uvicorn` em execução, abra no navegador:

- **Swagger UI (interativo):** http://127.0.0.1:8000/docs
- **Especificação OpenAPI (JSON):** http://127.0.0.1:8000/openapi.json

Para testar rotas protegidas no Swagger UI, faça login em `POST /auth/login`, copie o `accessToken` retornado e clique no botão **Authorize** no topo da página.

## Como Rodar os Testes

### 1. Testes Automatizados (`pytest`)
Com o `.venv` ativado na raiz do projeto, execute:

python -m pytest -v

### 2. Coleção Postman (`postman_collection.json`)
1. Importe `postman_collection.json` no Postman.
2. Mantenha a API rodando em `http://127.0.0.1:8000` (`baseUrl`).
3. Execute as pastas na ordem sugerida (`1. Auth` -> `2. Produtgit add README.mdos e Estoque` -> `3. Pedidos (Fluxo Principal)` -> `4. Pagamento Mock` -> `5. Erros e Regras de Negocio`). Os testes de login preenchem automaticamente `tokenCliente` e `tokenGerente`.