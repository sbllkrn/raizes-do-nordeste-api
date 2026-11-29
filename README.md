# Sistema Raízes do Nordeste — API Back-End (MVP)
# Karen O. S. S. - RU 4708055

# https://github.com/sbllkrn/raizes-do-nordeste-api/

API REST desenvolvida em Python com FastAPI e SQLAlchemy (persistência real em SQLite) para a rede de lanchonetes Raízes do Nordeste, cobrindo o Fluxo A (Pedido -> Pagamento mock -> Atualização de status) e o Fluxo B (Cadastro/consulta de produto e movimentação/saldo de estoque por unidade), além de autenticação JWT, controle de acesso por perfil e unidade, padrão de erro JSON e logs de auditoria (`X-Request-ID`).

## Links e Evidências Obrigatórias (Item 7.3)

- **Repositório Público:** https://github.com/sbllkrn/raizes-do-nordeste-api
- **URL do Swagger Local:** http://127.0.0.1:8000/docs
- **Rota do Swagger / OpenAPI:** `/docs` (interface interativa) e `/openapi.json` (especificação)
- **Arquivo da Coleção Postman:** `postman_collection.json` (na raiz deste repositório)

## Como Executar a API Localmente

1. Crie e ative o ambiente virtual:
   python -m venv .venv
   .venv\Scripts\activate

2. Instale as dependências:
   pip install -r requirements.txt

3. Inicie o servidor (o banco `raizes_do_nordeste.db` e o `seed.py` são criados automaticamente):
   uvicorn app.main:app --reload

4. Acesse o Swagger UI em:
   http://127.0.0.1:8000/docs

## Usuários Iniciais (`seed.py`)

- **Cliente:** `karen@raizesdonordeste.com.br` / `SenhaSegura@123` (perfil `CLIENTE`, saldo de 50 pontos)
- **Gerente:** `gerente@raizesdonordeste.com.br` / `Gerente@123` (perfil `GERENTE`, vinculado à unidade `1`)
- **Administrador:** `admin@raizesdonordeste.com.br` / `Admin@123` (perfil `ADMIN`)

## Como Executar os Testes (Postman e Pytest)

### 1. Via Coleção Postman (`postman_collection.json`)
1. Importe o arquivo `postman_collection.json` no Postman.
2. Garanta que a variável `baseUrl` esteja como `http://127.0.0.1:8000` e que o servidor `uvicorn` esteja rodando.
3. Execute as pastas na ordem sugerida:
   - **1. Auth** (`T01` e `T02` — salvam automaticamente `tokenCliente` e `tokenGerente` nas variáveis da coleção)
   - **2. Produtos e Estoque** (`T03` e `T04`)
   - **3. Pedidos (Fluxo Principal)** (`T05` e `T06`)
   - **4. Pagamento Mock** (`T07` e `T08`)
   - **5. Erros e Regras de Negócio** (`T09`, `T10`, `T11` e `T12`)

### 2. Via Testes Automatizados (`pytest`)
   python -m pytest -v