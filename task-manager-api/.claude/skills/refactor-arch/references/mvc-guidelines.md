# Guidelines de arquitetura MVC (Fase 3)

Regras da arquitetura-alvo. Uma API não tem telas: aqui, a **View** é a camada que define as rotas e formata a resposta HTTP.

## Sumário

1. Camadas e responsabilidades
2. Regra de dependência
3. Estrutura-alvo por stack
4. Composition root e compatibilidade de execução
5. Configuração
6. Erros
7. O que não fazer
8. Projeto que já tem camadas parciais

---

## 1. Camadas e responsabilidades

| Camada | Pasta | Faz | Não faz |
|---|---|---|---|
| **Config** | `config/` | lê variáveis de ambiente com padrões seguros e expõe um objeto de configuração | lógica, acesso a dados |
| **Model** | `models/` | entidades, schema, **todo** o acesso a dados (SQL parametrizado ou ORM), transações, consultas agregadas | ler `request`, montar resposta HTTP, regra de fluxo |
| **Controller** | `controllers/` | **concentra o fluxo da aplicação**: valida a entrada, aplica a regra de negócio, orquestra models e services, lança erros de domínio | SQL, objetos do framework HTTP (`request`, `res`), status code |
| **View / Routes** | `views/` (Flask) ou `routes/` (Express) | mapeia método e caminho para o controller, extrai dados da requisição, serializa a resposta (sem campos sensíveis) e define o status | regra de negócio, SQL |
| **Middleware** | `middlewares/` | preocupações transversais: tratamento central de erro, autenticação do token de administrador, log de requisição | regra de negócio |
| **Service** (opcional) | `services/` | adaptadores de integração externa: e-mail, gateway de pagamento, notificação | regra de negócio do domínio |

**Fluxo de uma requisição:** `View/Route` → `Controller` → `Model` (e `Service`, se houver) → resultado → `View` serializa → resposta. Erros sobem como exceções e o middleware de erro os converte em resposta.

## 2. Regra de dependência

- A View conhece o Controller. O Controller conhece Models e Services. Models conhecem a conexão ou sessão do banco.
- **Nunca** no sentido inverso: um Model não importa Controller nem View, e o Controller não importa o framework HTTP.
- Config é lida por quem compõe a aplicação (composition root) e passada adiante. Evite `import config` espalhado em camadas internas quando der para injetar.
- Dependências concretas (conexão, gateway) são criadas no composition root e passadas por parâmetro ou construtor. Isso resolve o AP-08 e o AP-12.

## 3. Estrutura-alvo por stack

Adapte os nomes dos arquivos ao domínio detectado na Fase 1: **um arquivo por recurso** em cada camada.

### Python / Flask

```
<projeto>/
├── app.py                      # ponto de entrada original, agora fino: chama create_app() e run
├── .env.example                # variáveis de ambiente documentadas, sem valores reais
├── requirements.txt
└── src/
    ├── __init__.py
    ├── app.py                  # create_app(): composition root (config, db, blueprints, middlewares)
    ├── config/
    │   ├── __init__.py
    │   └── settings.py
    ├── models/
    │   ├── __init__.py
    │   ├── database.py         # conexão/sessão e transação
    │   └── <recurso>_model.py
    ├── controllers/
    │   ├── __init__.py
    │   └── <recurso>_controller.py
    ├── views/
    │   ├── __init__.py
    │   └── <recurso>_routes.py # Blueprints
    ├── middlewares/
    │   ├── __init__.py
    │   ├── error_handler.py
    │   └── admin_auth.py
    └── services/               # só se houver integração externa
```

- Se o projeto usa Flask-SQLAlchemy, mantenha o ORM: os models continuam sendo `db.Model`, agora em `src/models/`.
- Scripts auxiliares (ex.: `seed.py`) continuam na raiz e funcionando. Se eles importam algo do arquivo de entrada (ex.: `from app import app, db`), o arquivo de entrada continua exportando esses nomes. Se importam módulos que mudaram de lugar, atualize os imports do script.

### Node.js / Express

```
<projeto>/
├── package.json                # scripts.start continua funcionando
├── .env.example
└── src/
    ├── app.js                  # ponto de entrada original: só chama o composition root e listen
    ├── server.js | container.js  (opcional) composition root: cria db, models, services, controllers, routes
    ├── config/
    │   └── index.js
    ├── models/
    │   ├── database.js         # conexão, schema/seed e helpers promisificados
    │   └── <recurso>.model.js
    ├── controllers/
    │   └── <recurso>.controller.js
    ├── routes/
    │   └── <recurso>.routes.js # express.Router()
    ├── middlewares/
    │   ├── errorHandler.js
    │   └── adminAuth.js
    └── services/
        └── <integracao>.service.js
```

## 4. Composition root e compatibilidade de execução

- **O comando de execução registrado na Fase 1 continua funcionando sem mudança:** `python app.py`, `npm start`, `node src/app.js`. O arquivo de entrada original vira um arquivo fino que delega ao composition root.
- O composition root é o **único** lugar que:
  1. carrega a configuração;
  2. cria a conexão ou sessão do banco;
  3. instancia models, services e controllers;
  4. registra rotas e middlewares.
- A porta padrão continua a mesma do original. O host e o debug passam a vir da configuração (seção 5), e o `listen`/`app.run` usa os dois: por exemplo, `app.listen(config.port, config.host)` no Express.

## 5. Configuração

- **Tudo o que varia por ambiente ou é segredo vem de variáveis de ambiente:** chave de sessão, credenciais, chaves de gateway, caminho ou URL do banco, host, porta, debug, origens de CORS, token de administrador.
- **Padrões seguros:**

| Variável | Padrão |
|---|---|
| `DEBUG` | `false` |
| `HOST` | `127.0.0.1` |
| `PORT` | a porta original |
| Caminho do banco | o mesmo do original (para não perder dados) |

- **Segredo ausente:**
  - `SECRET_KEY` sem valor: gere um valor aleatório na inicialização e registre um aviso no log. Nunca use um literal fixo.
  - Credencial de integração ausente: a integração fica desabilitada ou simulada, com aviso. A aplicação não quebra no boot.
  - `ADMIN_TOKEN` ausente: as rotas administrativas respondem 401 para todos.
- **`.env.example`:** documente cada variável, sem valores reais. Não adicione bibliotecas só para ler `.env`: `os.environ` e `process.env` bastam. Se a biblioteca já está no manifesto, pode usar.

## 6. Erros

- **Exceções de domínio no Controller:** crie poucas classes, por exemplo `ValidationError` (400), `NotFoundError` (404), `ConflictError` (409), `UnauthorizedError` (401). Python: `class AppError(Exception)` com `status_code`. Node: `class AppError extends Error` com `statusCode`.
- **Um handler central:**
  - Flask: `app.register_error_handler(AppError, ...)` e `Exception` → 500.
  - Express: um middleware `(err, req, res, next)` registrado por último.
  - Erros inesperados viram 500 com mensagem genérica e são logados com stack, **sem** devolver `str(e)` ao cliente.
- **Formato do corpo de erro:** o mesmo que o projeto já usa na maioria das respostas. Por exemplo, se 90% dos erros são `{"erro": "..."}`, mantenha `erro`. Não invente um formato novo.

## 7. O que não fazer

- Não troque de framework, de banco nem de ORM, e não adicione um ORM onde há SQL manual.
- Não adicione dependências novas quando a biblioteca padrão ou o framework instalado resolve. Exemplos: hash de senha com `werkzeug.security` no Flask e `crypto.scrypt` no Node.
- Não mude caminhos, métodos, nomes de campos do contrato nem status de sucesso das rotas. Mudanças de comportamento só para corrigir um finding, e cada uma fica listada.
- Não crie camadas vazias "por padrão". `services/` só existe se houver integração externa.
- Não implemente funcionalidades novas, como um sistema completo de login com JWT. Corrija o finding com o menor desenho correto e registre a pendência.
- Não apague dados nem arquivos de banco do usuário.

## 8. Projeto que já tem camadas parciais

Quando a Fase 1 classificar o projeto como "camadas parciais":

- **Localização:** mantenha as pastas de camada que já existem onde estão, normalmente na raiz (`models/`, `routes/`). Crie as que faltam ao lado delas (`controllers/`, `middlewares/`, `config/`) **sem** mover tudo para `src/`. Assim os imports e os scripts auxiliares continuam válidos. A estrutura com `src/` da seção 3 é para projetos sem camadas.
- Reaproveite o que está certo: models ORM, blueprints e nomes de arquivos que já seguem o padrão.
- Mova para os controllers a regra de negócio que está nas rotas. Use os métodos de domínio que já existem no model, em vez das cópias.
- Decida sobre `services/` e `utils/` sem uso:
  - se forem úteis, passe a usá-los (validação central, por exemplo);
  - se forem código morto sem uso previsto, remova e registre na lista de mudanças.
- **Não renomeie `routes/` para `views/`:** a pasta `routes/` é a camada View, desde que só contenha rotas e serialização.
