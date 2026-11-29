# Sistema Raízes do Nordeste — API Back-End (MVP)
# Karen O. S. S. - RU 4708055

# https://github.com/sbllkrn/raizes-do-nordeste-api/

API REST desenvolvida em Python com FastAPI e SQLAlchemy para o projeto multidisciplinar da rede de lanchonetes Raízes do Nordeste, contemplando autenticação JWT, controle de acesso por perfil e unidade, catálogo e estoque por unidade, pedidos multicanais (APP, TOTEM, BALCAO, PICKUP, WEB), prevenção de duplicidade por idempotência, cálculo de descontos em ordem de procedência, simulação de pagamento/estorno e diretrizes de LGPD.

## Arquitetura em Camadas

- `app/api/`: rotas HTTP, schemas de validação, dependências de autenticação/autorização e tratamento padronizado de erros (`X-Request-ID`).
- `app/application/`: casos de uso e serviços de aplicação (`auth_service`, `usuario_service`, `catalogo_estoque_service`, `pedido_service`, `pagamento_service`).
- `app/domain/`: enumerações, exceções de domínio e regras de negócio (`rules.py`).
- `app/infrastructure/`: conexão e configurações (`database.py`), modelos ORM (`models.py`), hash BCrypt e JWT (`security.py`), gateway simulado (`payment_gateway_mock.py`) e carga inicial (`seed.py`).
- `tests/`: suíte de testes automatizados com `pytest`.

## Como Executar Localmente

1. Crie e ative o ambiente virtual:
   python -m venv .venv
   .venv\Scripts\activate

2. Instale as dependências:
   pip install -r requirements.txt

3. (Opcional) Copie `.env.example` para `.env` e ajuste as variáveis de ambiente se necessário.

4. Suba a aplicação:
   uvicorn app.main:app --reload

5. Acesse a documentação interativa Swagger UI / OpenAPI em:
   - http://127.0.0.1:8000/docs
   - http://127.0.0.1:8000/openapi.json

## Usuários Iniciais (`seed.py`)

- Cliente: `karen@raizesdonordeste.com.br` / `SenhaSegura@123` (`CLIENTE`, saldo inicial de 50 pontos)
- Gerente: `gerente@raizesdonordeste.com.br` / `Gerente@123` (`GERENTE`, vinculado à unidade 1)
- Administrador: `admin@raizesdonordeste.com.br` / `Admin@123` (`ADMIN`)

## Executando os Testes

   python -m pytest -v