# Catálogo de anti-patterns (Fase 2)

Cada anti-pattern traz um ID estável, a severidade padrão, o nome usado no relatório, os sinais de detecção (conceituais, em Python e em JavaScript) e a transformação do `refactoring-playbook.md` que o corrige.

Os sinais descrevem **conceitos**: valem para qualquer stack. Os exemplos em Python e JavaScript são ilustrações e não esgotam os casos. Num projeto em outra linguagem, procure o equivalente.

## Sumário

| ID | Severidade | Nome no relatório | Correção |
|---|---|---|---|
| AP-01 | CRITICAL | SQL Injection | T01 |
| AP-02 | CRITICAL | Hardcoded Credentials | T02 |
| AP-03 | CRITICAL | Sensitive Data Exposure | T03 |
| AP-04 | CRITICAL | Insecure Password Storage | T04 |
| AP-05 | CRITICAL | Unauthenticated Admin/Destructive Endpoint | T05 |
| AP-06 | CRITICAL | God Class / God Module | T06 |
| AP-07 | HIGH | Business Logic in the Wrong Layer | T07 |
| AP-08 | HIGH | Global Mutable State | T08 |
| AP-09 | HIGH | Multi-step Operation Without Transaction | T09 |
| AP-10 | HIGH | Insecure Configuration Hardcoded | T02 |
| AP-11 | HIGH | Missing or Fake Authorization | T05 |
| AP-12 | HIGH | Tight Coupling Without Dependency Injection | T08 |
| AP-13 | MEDIUM | N+1 Queries | T10 |
| AP-14 | MEDIUM | Missing Input Validation | T11 |
| AP-15 | MEDIUM | Scattered or Swallowed Error Handling | T12 |
| AP-16 | MEDIUM | Duplicated Code | T07 |
| AP-17 | MEDIUM | Deprecated API Usage | T13 |
| AP-18 | MEDIUM | Inconsistent State / False Success | T09 |
| AP-19 | MEDIUM | Inconsistent Response Contract | T12 |
| AP-20 | MEDIUM | Callback Nesting (Pyramid of Doom) | T14 |
| AP-21 | LOW | Print/Console Logging | T15 |
| AP-22 | LOW | Magic Numbers and Strings | T16 |
| AP-23 | LOW | Unused Imports and Dead Code | T16 |
| AP-24 | LOW | Poor Naming | T16 |

**Como ajustar a severidade:** a severidade padrão vale na maioria dos casos. Suba um nível quando houver evidência de impacto maior, por exemplo uma validação ausente que permite fraude ou corrompe dados. Desça um nível quando o código for morto ou inalcançável. Toda mudança de severidade precisa de justificativa no campo `Description` do finding.

---

## CRITICAL

### AP-01 SQL Injection

- **O que é:** uma consulta montada por concatenação ou interpolação de texto com valor que vem de fora (request, parâmetro de função que recebe dado do usuário).
- **Sinais:**
  - Python: `cursor.execute("... " + x)`, `execute(f"... {x}")`, `execute("... %s" % x)`, `"... '" + nome + "'"`, `query += " AND campo = '" + valor + "'"`.
  - JavaScript: `` db.run(`... ${x}`) ``, `db.query("... " + req.body.x)`.
  - Qualquer stack: SQL que não usa placeholder (`?`, `%s`, `:nome`, `$1`) para valores variáveis.
- **Não confundir:**
  - Concatenação só de constantes, como nomes de coluna fixos.
  - Chamadas que já passam os valores separados: `execute("... ?", [x])`.
  - Concatenação de um `int` já convertido é menos grave, mas reporte assim mesmo: o padrão se copia.
- **Linhas:** cite cada `execute`/`run` afetado. Se forem muitos no mesmo arquivo, cite todas as linhas ou faixas.

### AP-02 Hardcoded Credentials

- **O que é:** um segredo literal no código: chave de sessão, senha de banco ou de SMTP, chave de API ou de gateway, token.
- **Sinais:**
  - Atribuições a nomes como `SECRET_KEY`, `password`, `pass`, `pwd`, `token`, `api_key`, `apiKey`, `secret` com valor literal.
  - Prefixos de chave real: `pk_live_`, `sk_live_`, `AKIA`, `ghp_`, `xox`.
  - Objetos de configuração com credenciais literais, como `config = { dbPass: "..." }`.
- **Não confundir:**
  - Leitura de ambiente (`os.environ`, `process.env`) sem valor literal sensível como padrão.
  - Valores de exemplo em `.env.example`.
- **Agravante:** o segredo também é devolvido numa resposta ou gravado em log. Nesse caso, reporte o AP-03 junto.

### AP-03 Sensitive Data Exposure

- **O que é:** dado sensível saindo por resposta HTTP, log ou mensagem de erro.
- **Sinais:**
  - Serialização de usuário que inclui `senha`, `password`, `pass` ou o hash; `to_dict()` com o campo de senha.
  - Endpoint de status ou health devolvendo segredo, caminho de arquivo, flag de debug ou ambiente.
  - Log com número de cartão, CVV, senha, token ou chave: `print(... cartão ...)`, `console.log(\`... ${card} ...\`)`.
  - `str(e)` ou `err.message` de exceção interna devolvido ao cliente. Isso é AP-15, mas vira AP-03 quando expõe SQL, caminho ou segredo.

### AP-04 Insecure Password Storage

- **O que é:** senha guardada em texto puro, com hash rápido sem salt (MD5, SHA-1, SHA-256 puro) ou com uma "criptografia" caseira.
- **Sinais:**
  - Python: `INSERT ... senha` com o valor recebido; `hashlib.md5(`, `hashlib.sha1(` aplicados à senha; comparação `senha = '...'` na própria consulta.
  - JavaScript: funções próprias de "hash" com base64, repetição ou corte de string; `crypto.createHash('md5')` em senha.
  - Seeds com senhas literais que vão para o banco sem hash.
- **Correto, não reportar:**
  - Python: `werkzeug.security.generate_password_hash`, `bcrypt`, `argon2`, `hashlib.scrypt` / `pbkdf2_hmac` com salt.
  - Node: `crypto.scrypt`, `bcrypt`.

### AP-05 Unauthenticated Admin/Destructive Endpoint

- **O que é:** uma rota que executa operação administrativa ou destrutiva sem nenhuma verificação de identidade.
- **Sinais**, sem decorator, middleware ou checagem de token antes do handler:
  - caminhos sob `/admin`;
  - rotas que executam SQL ou código recebido, ou que apagam a base inteira (reset, wipe);
  - relatórios financeiros ou de faturamento;
  - exclusão de usuário ou de conta.
- **Na Fase 3:** essas rotas continuam existindo e passam a exigir o token de administrador (T05). Sem o token, respondem 401, e essa é uma mudança de comportamento listada.
- **Também:**
  - Rota que executa SQL recebido no corpo da requisição. É o caso mais grave: reporte também como AP-01.

### AP-06 God Class / God Module

- **O que é:** um arquivo ou classe que acumula responsabilidades de camadas diferentes: acesso a dados, regra de negócio, roteamento, configuração e formatação.
- **Sinais:**
  - Uma classe ou arquivo que cria schema ou conexão **e** registra rotas **e** aplica regra de negócio.
  - Um único `models.py` com SQL de vários domínios mais regras (descontos, estoque, notificações).
  - Arquivo grande (centenas de linhas) que é importado por quase todos os outros.
- **Linhas:** cite a faixa inteira do arquivo ou da classe (`arquivo:1-350`) e, na descrição, as responsabilidades misturadas.

---

## HIGH

### AP-07 Business Logic in the Wrong Layer

- **O que é:** uma regra de negócio dentro da camada HTTP (rota ou handler) ou espalhada por ela, em vez de concentrada no controller ou no model.
- **Sinais:**
  - Handlers com cálculos, regras de status, de prazo, de desconto ou de estoque, várias validações encadeadas e efeitos colaterais (envio de e-mail, notificação) no corpo.
  - A mesma regra calculada em vários handlers.
  - Um método do model que implementa a regra existe e não é usado.
  - Pastas `services/` ou `utils/` que existem e não são chamadas pelas rotas: são camadas só de fachada.

### AP-08 Global Mutable State

- **O que é:** um estado compartilhado de nível de módulo, alterado em tempo de execução.
- **Sinais:**
  - Conexão de banco global (variável de módulo `= None` preenchida com `global` na primeira chamada), sobretudo com `check_same_thread=False`.
  - Caches em objetos globais (`cache = {}` de módulo) sem limite nem escopo.
  - Contadores ou acumuladores exportados (`let contador = 0` exportado), inclusive quando são exportados por valor e ficam enganosos.

### AP-09 Multi-step Operation Without Transaction

- **O que é:** uma operação que precisa ser atômica e é executada em passos soltos: verificar e depois agir, ou várias inserções dependentes.
- **Sinais:**
  - `SELECT` de estoque ou saldo, seguido de `INSERT` do registro e `UPDATE` do saldo, sem `BEGIN`/`commit` único e sem rollback no erro.
  - Uma cadeia de callbacks que insere matrícula, depois pagamento, depois auditoria, sem transação.
  - `commit()` só no fim de um laço, sem `try/except` com `rollback()`.

### AP-10 Insecure Configuration Hardcoded

- **O que é:** configuração de execução insegura fixada no código.
- **Sinais:**
  - `debug=True` ou `DEBUG = True` em `app.run`/`app.config`.
  - Host `0.0.0.0` fixo.
  - `CORS(app)` sem origens, ou `cors()` sem opções.
  - Porta e caminho de banco literais, quando acompanham o resto.
- **Severidade:** debug ligado com host aberto expõe o depurador remoto e fica HIGH. CORS aberto sozinho pode cair para MEDIUM.

### AP-11 Missing or Fake Authorization

- **O que é:** a aplicação simula autenticação ou deixa o cliente escolher o próprio privilégio.
- **Sinais:**
  - O token devolvido é uma string previsível (`'token-' + id`, valor fixo, base64 do id) e nenhuma rota o verifica.
  - O cadastro **ou a alteração** de usuário aceita `role`/`tipo` = `admin` vindo do corpo, sem exigir um administrador.
  - A alteração de usuário aceita senha ou situação da conta (ativa/inativa) sem verificar quem chama.
  - O login devolve dados e nenhuma rota exige sessão.
- **Atenção:** implementar um sistema completo de autenticação é decisão de produto. Na Fase 3, corrija o que é escalada de privilégio (T05) e registre o resto como pendência. Trocar a senha ou a situação da conta de outra pessoa é tomada de conta, ou seja, escalada de privilégio: corrija com a T05, não deixe como pendência.

### AP-12 Tight Coupling Without Dependency Injection

- **O que é:** um componente que cria as próprias dependências concretas e por isso não pode ser testado nem configurado.
- **Sinais:**
  - O construtor abre o banco (`new sqlite3.Database(':memory:')`).
  - Funções de negócio que chamam um acessor de conexão **global** importado de módulo. Receber um provedor de conexão pelo construtor não é smell.
  - Integrações externas (gateway, SMTP) instanciadas dentro do handler.

---

## MEDIUM

### AP-13 N+1 Queries

- **O que é:** uma consulta por item de uma lista já carregada.
- **Sinais:**
  - Uma consulta dentro de `for`/`forEach`: `for row in rows: cursor.execute(...)`.
  - `Model.query.get(x.user_id)` dentro de um laço.
  - `len(user.tasks)` (relacionamento lazy) por usuário.
  - `db.get(...)` dentro de `forEach` em callbacks.
  - Contagens repetidas (`.count()` por status ou categoria) onde caberia um `GROUP BY`.

### AP-14 Missing Input Validation

- **O que é:** entrada usada sem validar tipo, faixa ou formato.
- **Sinais:**
  - Quantidades e valores sem checagem de sinal ou de faixa.
  - Comparação de número com valor que pode ser texto (`nivel < 1` com string gera erro 500).
  - E-mail, cartão ou cor sem formato.
  - `request.get_json()` usado sem checar `None`.
  - Validadores que existem e não são usados.
- **Subir para HIGH:** quando a falta de validação permite fraude ou corrupção, como um valor negativo que gera crédito, saldo ou estoque indevido.

### AP-15 Scattered or Swallowed Error Handling

- **O que é:** um tratamento de erro repetido em cada função, genérico demais ou que engole a causa.
- **Sinais:**
  - `try/except Exception as e: return {"erro": str(e)}, 500` copiado em todos os handlers.
  - `except:` nu.
  - Callbacks que recebem `err` e o ignoram.
  - Nenhum `errorhandler` ou middleware de erro registrado.

### AP-16 Duplicated Code

- **O que é:** o mesmo bloco de lógica ou de mapeamento repetido.
- **Sinais:**
  - O mesmo `dict`/objeto montado campo a campo em vários lugares.
  - Duas funções quase iguais que diferem por um filtro.
  - A mesma regra (por exemplo, "atrasado") copiada em vários handlers.
  - A mesma validação no POST e no PUT.

### AP-17 Deprecated API Usage

- **O que é:** uso de uma API marcada como obsoleta ou removida na versão em uso da linguagem, do framework ou de uma biblioteca.
- **Como detectar:**
  1. Compare o código com a tabela abaixo.
  2. Na Fase 2, a detecção é **estática** (código, manifesto e lockfile): nada é executado antes da confirmação. A execução com avisos ligados (`python -W default`, `node --trace-deprecation`) acontece na rodada "antes" da Fase 3 (`validation.md`, seção 7) e pode revelar ocorrências adicionais.
  3. Nos lockfiles, procure pacotes com o campo `"deprecated"` (em `package-lock.json`) ou avisos `npm warn deprecated`.
- **Recomendação:** sempre aponte o equivalente moderno.

| Stack | API obsoleta | Equivalente moderno |
|---|---|---|
| Python 3.12+ | `datetime.utcnow()`, `datetime.utcfromtimestamp()` | `datetime.now(timezone.utc)`, `datetime.fromtimestamp(ts, tz=timezone.utc)` |
| Python 3.12 | módulos `distutils`, `imp` (removidos) | `setuptools`/`sysconfig`, `importlib` |
| Python 3.12 | adaptadores padrão de `datetime` do `sqlite3` | adaptadores explícitos ou texto ISO 8601 |
| Python | `logging.warn()` | `logging.warning()` |
| SQLAlchemy 2.x | `Query.get()` / `Model.query.get(id)` | `db.session.get(Model, id)` |
| Flask 2.3+ | `@app.before_first_request`, `app.json_encoder` / `flask.json.JSONEncoder` | inicialização dentro de `create_app()`, `app.json` (provider) |
| setuptools | `pkg_resources` | `importlib.metadata`, `importlib.resources` |
| Node.js | `new Buffer()` / `Buffer()` | `Buffer.from()`, `Buffer.alloc()` |
| Node.js | `url.parse()` | `new URL()` |
| Node.js | `fs.exists()` | `fs.existsSync()`, `fs.promises.access()` |
| Node.js | `crypto.createCipher()` (removido) | `crypto.createCipheriv()` |
| Node.js | `util.isArray()` e similares | `Array.isArray()` e verificações nativas |
| Express 4 | `req.param()`, `res.send(status)`, `res.json(status, body)`, `app.del()` | `req.params`/`req.query`/`req.body`, `res.sendStatus()`, `res.status().json()`, `app.delete()` |
| Express | `bodyParser()` genérico | `express.json()`, `express.urlencoded()` |

- **Severidade:** MEDIUM. Sobe para HIGH se a API já foi **removida** na versão instalada, porque aí quebra. Dependência transitiva obsoleta fica MEDIUM, e a recomendação é atualizar o pacote que a puxa.

### AP-18 Inconsistent State / False Success

- **O que é:** uma operação deixa dados incoerentes ou responde sucesso sem ter feito o que diz.
- **Sinais:**
  - `DELETE` de entidade-pai que deixa filhos órfãos (itens, pagamentos, vínculos).
  - `UPDATE`/`DELETE` que responde 200 sem checar se a linha existia (sem `rowcount` ou `changes`).
  - Mensagem ou log que promete um efeito ("estornar", "notificar") que o código não executa.

### AP-19 Inconsistent Response Contract

- **O que é:** respostas e erros em formatos diferentes na mesma API.
- **Sinais:**
  - Sucesso em JSON e erro em texto puro (`res.send("Erro")`).
  - Erros ora `{"erro": ...}`, ora `{"error": ...}`, ora a página HTML padrão do framework.
  - Content-Type variando entre rotas equivalentes.

### AP-20 Callback Nesting (Pyramid of Doom)

- **O que é:** fluxo assíncrono em callbacks aninhados em vários níveis, com tratamento de erro repetido ou ausente.
- **Sinais:** três ou mais níveis de `function(err, ...)`/`(err, row) =>` aninhados, com contadores manuais de pendências (`pending--; if (pending === 0)`).

---

## LOW

### AP-21 Print/Console Logging

- **O que é:** `print()` ou `console.log()` usado como log da aplicação.
- **Sinais:** mensagens de operação, erro ou "notificação" por `print`/`console.log`, sem nível nem formato. Se houver dado sensível no texto, reporte o AP-03 também.

### AP-22 Magic Numbers and Strings

- **O que é:** um literal com significado de negócio solto no código.
- **Sinais:**
  - Faixas e percentuais de desconto.
  - Limites de tamanho.
  - Listas de status, categorias ou papéis repetidas em vários lugares.
  - Prefixos e regras codificados por número (`startsWith('9')` decidindo uma regra), contagens de iteração.

### AP-23 Unused Imports and Dead Code

- **O que é:** imports, funções, classes, constantes ou dependências declaradas que nada usa.
- **Sinais:** confirme com `Grep` que o símbolo não aparece fora da própria definição. Vale também para pacotes no manifesto que nenhum arquivo importa.

### AP-24 Poor Naming

- **O que é:** nomes que escondem o significado.
- **Sinais:**
  - Variáveis de uma letra fora de laços curtos (`a`, `x`, `n`, `t2`).
  - Campos de API abreviados (`nm`, `ml`, `qt`).
  - Nomes que sobrepõem built-ins (`id`, `type`, `list`).
  - Sufixos numéricos (`cursor2`, `cursor3`).
- **Atenção:** renomear campos do **contrato da API** muda o comportamento. Reporte, mas na Fase 3 só renomeie variáveis internas.
