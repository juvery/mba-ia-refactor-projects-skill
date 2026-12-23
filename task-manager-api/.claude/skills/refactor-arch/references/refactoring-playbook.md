# Playbook de refatoração (Fase 3)

Transformações concretas, com código de antes e depois, para cada anti-pattern do catálogo.

Os exemplos usam um domínio neutro, de **reservas de eventos** (`eventos`, `reservas`, `clientes`, `pagamentos`). Adapte-os aos nomes do projeto e **mantenha o contrato HTTP**: caminhos, métodos, campos e status de sucesso. As exceções são as mudanças que corrigem um finding, e cada uma vai para a lista de mudanças de comportamento.

## Sumário

| ID | Transformação | Corrige |
|---|---|---|
| T01 | Parametrizar consultas | AP-01 |
| T02 | Extrair configuração e segredos para o ambiente | AP-02, AP-10 |
| T03 | Tirar dado sensível de respostas e logs | AP-03 |
| T04 | Hash de senha forte | AP-04 |
| T05 | Proteger rotas administrativas e privilégios com token | AP-05, AP-11 |
| T06 | Quebrar God Class em Model, Controller e View | AP-06 |
| T07 | Mover regra de negócio para o Controller ou Model e deduplicar | AP-07, AP-16 |
| T08 | Substituir estado global por dependência injetada | AP-08, AP-12 |
| T09 | Envolver operação em transação e checar o efeito | AP-09, AP-18 |
| T10 | Eliminar N+1 com JOIN, carregamento antecipado ou agregação | AP-13 |
| T11 | Validar a entrada no Controller | AP-14 |
| T12 | Erros de domínio e handler central | AP-15, AP-19 |
| T13 | Substituir API obsoleta | AP-17 |
| T14 | Achatar callbacks com async/await | AP-20 |
| T15 | Logging com níveis | AP-21 |
| T16 | Constantes nomeadas, limpeza e nomes | AP-22, AP-23, AP-24 |

**Ordem de aplicação recomendada:**

1. T06: crie a estrutura.
2. T02 e T08: configuração e dependências.
3. T12: erros.
4. T01, T03, T04, T05 e T09: segurança e integridade.
5. T07, T10, T11 e T13: regra de negócio, desempenho e validação.
6. T14, T15 e T16: acabamento.

**Teste de boot**, obrigatório, depois de escrever todo o código e **antes** da rodada "depois", numa chamada de ferramenta só dele, com as variáveis do banco descartável de `validation.md` na mesma linha. Não encadeie a rodada no mesmo comando (`&&`, `|| exit`): veja o resultado do boot e só então, na chamada seguinte, rode a rodada "depois".
- **Flask:** importe o módulo de entrada com o interpretador do projeto, por exemplo `<python do projeto> -c "import app"`. O `app.run` precisa estar sob `if __name__ == "__main__"`, para o import não abrir a porta;
- **Express:** carregue o composition root e crie a aplicação sem chamar `listen`, por exemplo `node -e "Promise.resolve(require('./src/<composition root>').createApp()).then(() => process.exit(0), (e) => { console.error(e); process.exit(1); })"`, com o nome da função que o projeto usa.

Se o boot falhar, corrija e repita antes de seguir. Não há validação de boot entre os grupos de transformações: esta é a que vale.

---

## T01 Parametrizar consultas (AP-01)

**Python (sqlite3)**

```python
# Antes
cursor.execute("SELECT * FROM eventos WHERE id = " + str(evento_id))
cursor.execute("SELECT * FROM clientes WHERE email = '" + email + "' AND senha = '" + senha + "'")

# Depois
cursor.execute("SELECT * FROM eventos WHERE id = ?", (evento_id,))
cursor.execute("SELECT * FROM clientes WHERE email = ?", (email,))  # senha conferida fora da SQL (T04)
```

**Filtros dinâmicos:** monte as cláusulas com placeholders e uma lista de parâmetros. A f-string abaixo só junta cláusulas fixas; os valores vão em `params`.

```python
# Antes
sql = "SELECT * FROM eventos WHERE 1=1"
if termo:
    sql += " AND titulo LIKE '%" + termo + "%'"
if cidade:
    sql += " AND cidade = '" + cidade + "'"

# Depois
clausulas, params = ["1=1"], []
if termo:
    clausulas.append("(titulo LIKE ? OR descricao LIKE ?)")
    params += [f"%{termo}%", f"%{termo}%"]
if cidade:
    clausulas.append("cidade = ?")
    params.append(cidade)
cursor.execute(f"SELECT * FROM eventos WHERE {' AND '.join(clausulas)}", params)
```

**JavaScript (sqlite3, pg)**

```javascript
// Antes
db.get(`SELECT * FROM clientes WHERE email = '${email}'`, cb);
// Depois
db.get('SELECT * FROM clientes WHERE email = ?', [email], cb);   // sqlite3
pool.query('SELECT * FROM clientes WHERE email = $1', [email]);   // pg
```

---

## T02 Extrair configuração e segredos para o ambiente (AP-02, AP-10)

**Python**

```python
# Antes (arquivo de entrada)
app.config["SECRET_KEY"] = "chave-fixa-no-codigo"
app.run(host="0.0.0.0", port=8080, debug=True)

# Depois (src/config/settings.py)
import logging
import os
import secrets

logger = logging.getLogger(__name__)

def _bool(valor, padrao=False):
    return padrao if valor is None else valor.strip().lower() in ("1", "true", "yes", "on")

class Settings:
    def __init__(self, env=os.environ):
        self.SECRET_KEY = env.get("SECRET_KEY") or secrets.token_hex(32)
        if not env.get("SECRET_KEY"):
            logger.warning("SECRET_KEY não definida; usando chave aleatória desta execução")
        self.DEBUG = _bool(env.get("DEBUG"), False)
        self.HOST = env.get("HOST", "127.0.0.1")
        self.PORT = int(env.get("PORT", "8080"))                # a porta original como padrão
        self.DATABASE_PATH = env.get("DATABASE_PATH", "dados.db")  # o caminho original como padrão
        self.ADMIN_TOKEN = env.get("ADMIN_TOKEN")               # None => rotas admin respondem 401
        self.CORS_ORIGINS = env.get("CORS_ORIGINS", "")         # vazio => CORS desligado

# Depois (arquivo de entrada original, agora fino)
from src.app import create_app

app = create_app()

if __name__ == "__main__":
    s = app.config["SETTINGS"]
    app.run(host=s.HOST, port=s.PORT, debug=s.DEBUG)
```

**JavaScript**

```javascript
// Antes
const config = { smtpPassword: 'senha-do-smtp', apiKey: 'sk_live_exemplo', port: 8080 };

// Depois (src/config/index.js)
const config = Object.freeze({
  port: Number(process.env.PORT || 8080),
  host: process.env.HOST || '127.0.0.1',
  dbPath: process.env.DB_PATH || ':memory:',      // padrão = comportamento original
  apiKey: process.env.API_KEY || null,            // null => integração simulada, com aviso
  adminToken: process.env.ADMIN_TOKEN || null,
});
module.exports = config;
```

**Acabamento:** registre todas as variáveis num `.env.example` sem valores reais. Segredo que esteve no repositório deve ser considerado vazado; recomende a rotação no resumo final.

---

## T03 Tirar dado sensível de respostas e logs (AP-03)

**Serialização explícita (lista de campos permitidos)**

```python
# Antes
return {"id": c["id"], "nome": c["nome"], "email": c["email"], "senha": c["senha"]}
# ou um to_dict() que inclui o campo de senha

# Depois
CAMPOS_PUBLICOS_CLIENTE = ("id", "nome", "email", "criado_em")

def serializar_cliente(registro) -> dict:
    dados = dict(registro)  # aceita dict e sqlite3.Row (em Row, "in" testa valores, não chaves)
    return {k: dados[k] for k in CAMPOS_PUBLICOS_CLIENTE if k in dados}
```

- **Endpoint de status:** devolva só o estado e as contagens. Tire segredos, caminhos de arquivo, flag de debug e nome de ambiente.
- **Logs:** mascare o dado sensível.

```javascript
// Antes
console.log(`Cobrando cartão ${cardNumber} com a chave ${config.apiKey}`);
// Depois
logger.info('payment.charging', { cardLast4: String(cardNumber).slice(-4) });
```

---

## T04 Hash de senha forte (AP-04)

**Python:** o Werkzeug já vem com o Flask, então não há dependência nova.

```python
# Antes
cursor.execute("INSERT INTO clientes (email, senha) VALUES (?, ?)", (email, senha))
self.senha = hashlib.md5(senha.encode()).hexdigest()

# Depois
from werkzeug.security import check_password_hash, generate_password_hash

cursor.execute("INSERT INTO clientes (email, senha) VALUES (?, ?)", (email, generate_password_hash(senha)))

def autenticar(email, senha):
    cliente = cliente_model.buscar_por_email(email)  # SQL parametrizada, sem a senha
    if cliente and check_password_hash(cliente["senha"], senha):
        return cliente
    return None
```

**JavaScript:** o `crypto` é nativo.

```javascript
// Antes
function hash(pwd) { return Buffer.from(pwd).toString('base64').slice(0, 10); }

// Depois
const crypto = require('crypto');
function hashPassword(plain) {
  const salt = crypto.randomBytes(16).toString('hex');
  const hash = crypto.scryptSync(plain, salt, 64).toString('hex');
  return `scrypt$${salt}$${hash}`;
}
function verifyPassword(plain, stored) {
  const [, salt, hash] = String(stored).split('$');
  if (!salt || !hash) return false;
  const expected = Buffer.from(hash, 'hex');
  const candidate = crypto.scryptSync(plain, salt, expected.length);
  return candidate.length === expected.length && crypto.timingSafeEqual(candidate, expected);
}
```

**Dados existentes:**

- Seeds passam a gravar o hash. Assim as credenciais de exemplo continuam funcionando no login.
- Se houver um banco persistente com senhas no formato antigo, não o apague. Registre a migração como pendência, ou aceite o formato antigo só na verificação e regrave com hash forte no primeiro login bem-sucedido.

---

## T05 Proteger rotas administrativas e privilégios com token (AP-05, AP-11)

```python
# Antes: qualquer requisição anônima executa a operação
@app.route("/admin/limpar-base", methods=["POST"])
def limpar_base():
    db.execute("DELETE FROM reservas"); db.commit()
    return jsonify({"ok": True})
```

**Flask:** compara bytes. Com `str` contendo caractere não ASCII, o `compare_digest` lança exceção.

```python
# src/middlewares/admin_auth.py
import hmac
from functools import wraps
from flask import current_app, request
from src.errors import UnauthorizedError

def token_admin_valido() -> bool:
    esperado = (current_app.config["SETTINGS"].ADMIN_TOKEN or "").encode()
    enviado = request.headers.get("Authorization", "").removeprefix("Bearer ").strip().encode()
    return bool(esperado) and hmac.compare_digest(enviado, esperado)

def require_admin(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not token_admin_valido():
            raise UnauthorizedError("Token de administrador ausente ou inválido")
        return view(*args, **kwargs)
    return wrapper

# na View
@bp.route("/admin/limpar-base", methods=["POST"])
@require_admin
def limpar_base():
    return jsonify(controller.limpar_base())
```

**Express:** `timingSafeEqual` exige o mesmo tamanho em bytes.

```javascript
// src/middlewares/adminAuth.js
const crypto = require('crypto');
const { UnauthorizedError } = require('../errors');
module.exports = (adminToken) => (req, res, next) => {
  const sent = Buffer.from((req.get('Authorization') || '').replace(/^Bearer\s+/i, ''));
  const expected = Buffer.from(adminToken || '');
  const ok = expected.length > 0 && sent.length === expected.length && crypto.timingSafeEqual(sent, expected);
  if (!ok) return next(new UnauthorizedError('Token de administrador ausente ou inválido'));
  return next();
};
// router.get('/api/admin/relatorio-receita', adminAuth(config.adminToken), handler)
```

**Escalada de privilégio e tomada de conta:** enquanto o projeto não tiver login real, só o token de administrador permite:

- definir um papel privilegiado, no cadastro **e** na alteração;
- alterar a senha de uma conta existente: quem troca a senha de outra pessoa entra na conta dela;
- alterar a situação (ativa/inativa) de uma conta existente.

O cadastro público continua aceitando a senha da própria conta nova. A alteração anônima de nome e e-mail de outra conta fica como pendência declarada do AP-11.

Cheque a autorização **antes** das regras de negócio, como e-mail repetido: sem token, a resposta é sempre 401, e não 409 ou 400.

```python
# Antes: o PUT grava papel, senha e situação vindos do corpo
#   -> qualquer um vira admin, troca a senha de outro cliente ou desativa a conta dele
# Depois (controller)
def checar_papel_no_cadastro(dados, chamada_admin: bool, padrao="comum"):
    papel = dados.get("papel", padrao)
    if papel != padrao and not chamada_admin:
        raise UnauthorizedError("Somente administradores podem atribuir esse papel")
    return papel

def checar_alteracao_protegida(cliente, dados, chamada_admin: bool):
    muda_dado_protegido = (
        "senha" in dados
        or dados.get("papel", cliente.papel) != cliente.papel
        or dados.get("ativo", cliente.ativo) != cliente.ativo
    )
    if muda_dado_protegido and not chamada_admin:
        raise UnauthorizedError("Somente administradores podem alterar senha, papel ou situação")

# na View
#   POST /clientes     -> controller.criar(dados, chamada_admin=token_admin_valido())
#   PUT /clientes/<id> -> controller.atualizar(cliente_id, dados, chamada_admin=token_admin_valido())
```

**Formato do 401:** use o formato de erro que o projeto já usa (T12).

---

## T06 Quebrar God Class em Model, Controller e View (AP-06)

```python
# Antes: um arquivo faz tudo
@app.route("/eventos", methods=["POST"])
def criar_evento():
    dados = request.get_json()
    if dados["vagas"] < 0: return jsonify({"erro": "Vagas inválidas"}), 400
    cursor.execute("INSERT INTO eventos (titulo, vagas) VALUES ('" + dados["titulo"] + "', " + str(dados["vagas"]) + ")")
    db.commit()
    return jsonify({"id": cursor.lastrowid}), 201

# Depois
# src/models/evento_model.py
class EventoModel:
    def __init__(self, get_db):      # recebe o provedor de conexão (T08), não a conexão
        self.get_db = get_db
    def criar(self, titulo, vagas):
        db = self.get_db()
        with db:
            cur = db.execute("INSERT INTO eventos (titulo, vagas) VALUES (?, ?)", (titulo, vagas))
        return cur.lastrowid

# src/controllers/evento_controller.py
class EventoController:
    def __init__(self, eventos):
        self.eventos = eventos
    def criar(self, dados):
        validar_evento(dados)        # T11; lança ValidationError
        return self.eventos.criar(dados["titulo"], dados["vagas"])

# src/views/evento_routes.py
def criar_blueprint(controller):
    bp = Blueprint("eventos", __name__)
    @bp.route("/eventos", methods=["POST"])
    def criar_evento():
        novo_id = controller.criar(request.get_json(silent=True) or {})
        return jsonify({"id": novo_id}), 201
    return bp
```

**Express:** o mesmo corte. Uma classe que cria o banco, registra rotas e processa regras vira:

- `models/database.js`, com a conexão, o schema e os dados iniciais;
- `models/*.model.js`, com o acesso a dados;
- `controllers/*.controller.js`, com o fluxo;
- `routes/*.routes.js`, com os `express.Router()` (T14);
- o arquivo de entrada só compõe e chama o `listen`.

---

## T07 Mover regra de negócio para o Controller ou Model e deduplicar (AP-07, AP-16)

```python
# Antes: a mesma regra copiada em vários handlers
if a.fim_vigencia and a.fim_vigencia < agora and a.status not in ("cancelada", "encerrada"):
    resposta["expirada"] = True

# Depois: uma regra no model, usada por todos
STATUS_FINAIS = ("cancelada", "encerrada")

class Assinatura(db.Model):
    def expirada(self, agora=None):
        agora = agora or utcnow()   # helper do T13
        return bool(self.fim_vigencia and self.fim_vigencia < agora and self.status not in STATUS_FINAIS)

# handler ou controller
resposta["expirada"] = assinatura.expirada()
```

- **Método de domínio que já existe e não é usado:** passe a usá-lo, em vez de manter as cópias.
- **Mapeamentos repetidos:** um único `to_dict`/serializer por entidade.
- **Validações repetidas no POST e no PUT:** uma função de validação com o parâmetro `parcial=True` para o PUT.
- **Efeitos colaterais no handler** (enviar e-mail, notificar): passam para um service chamado pelo controller.

---

## T08 Substituir estado global por dependência injetada (AP-08, AP-12)

**Flask com sqlite3: uma conexão por requisição, schema criado no boot**

```python
# Antes: conexão global, que também cria o schema e os dados iniciais na primeira chamada
_conn = None
def get_db():
    global _conn
    if _conn is None:
        _conn = sqlite3.connect("dados.db", check_same_thread=False)
        _conn.execute("CREATE TABLE IF NOT EXISTS eventos (...)")
        # ... dados iniciais
    return _conn

# Depois (src/models/database.py)
import sqlite3
from flask import current_app, g

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["SETTINGS"].DATABASE_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db

def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_db():
    """Cria as tabelas e os dados iniciais, como o original fazia. É idempotente."""
    db = get_db()
    with db:
        db.execute("CREATE TABLE IF NOT EXISTS eventos (...)")
        if db.execute("SELECT COUNT(*) FROM eventos").fetchone()[0] == 0:
            db.executemany("INSERT INTO eventos (titulo, vagas) VALUES (?, ?)", DADOS_INICIAIS)

def init_app(app):
    app.teardown_appcontext(close_db)

# src/app.py (composition root)
def create_app(settings=None):
    settings = settings or Settings()
    app = Flask(__name__)
    app.config["SETTINGS"] = settings
    app.config["SECRET_KEY"] = settings.SECRET_KEY
    database.init_app(app)
    with app.app_context():
        database.init_db()                       # o schema existe antes da primeira requisição
    eventos = EventoModel(database.get_db)       # injeta o provedor de conexão
    controller = EventoController(eventos)
    app.register_blueprint(criar_blueprint(controller))
    register_error_handlers(app)
    return app
```

- **Por que injetar `get_db` e não a conexão:** a conexão do sqlite3 pertence à thread que a criou, e a do `g` é fechada no fim de cada requisição. Os models recebem o provedor e chamam `self.get_db()` a cada operação.
- **O que continua sendo smell (AP-12):** chamar um acessor **global** importado de módulo dentro de funções de negócio. Receber o provedor pelo construtor resolve o problema.

**Express: injeção pelo construtor**

```javascript
// Antes
class LegacyApp { constructor() { this.db = new sqlite3.Database(':memory:'); } }

// Depois
class ReservaModel { constructor(db) { this.db = db; } /* ... */ }
// composition root
const db = createDatabase(config.dbPath);   // cria schema e dados iniciais
const reservas = new ReservaModel(db);
const controller = new ReservaController({ reservas, eventos, pagamentos, gateway });
```

- **Banco em memória (`:memory:`):** cada conexão é um banco diferente. Mantenha **uma** conexão criada no composition root e injetada, e serialize as transações (T09).
- **Caches e acumuladores globais:** remova-os se forem código morto. Se forem usados, passe-os a um objeto injetado, com limite de tamanho.

---

## T09 Envolver operação em transação e checar o efeito (AP-09, AP-18)

```python
# Antes: confere, depois age, em passos soltos e sem rollback
evento = db.execute("SELECT vagas FROM eventos WHERE id = " + str(evento_id)).fetchone()
if evento["vagas"] < quantidade:
    return {"erro": "Sem vagas"}
db.execute("INSERT INTO reservas ...")
db.execute("UPDATE eventos SET vagas = vagas - " + str(quantidade) + " WHERE id = " + str(evento_id))
db.commit()
```

**Python (sqlite3):** o `with db:` faz commit no sucesso e rollback na exceção.

```python
def reservar(self, cliente_id, evento_id, quantidade):
    db = self.get_db()
    with db:  # transação única
        cur = db.execute(
            "UPDATE eventos SET vagas = vagas - ? WHERE id = ? AND vagas >= ?",
            (quantidade, evento_id, quantidade))
        if cur.rowcount == 0:
            raise AppError("Sem vagas para o evento", status=400)  # status e mensagem do original
        cur = db.execute("INSERT INTO reservas (cliente_id, evento_id, quantidade) VALUES (?, ?, ?)",
                         (cliente_id, evento_id, quantidade))
        return cur.lastrowid
```

- O `UPDATE ... WHERE vagas >= ?` com checagem do `rowcount` elimina o "confere e depois age".
- **Status e mensagem** são os do original (aqui, 400). Um status diferente, como 409, é mudança de comportamento e só entra se corrigir um finding.

**Node (sqlite3 com uma conexão única):** use helpers promisificados (T14) e uma fila **para todo acesso ao banco**, não só para as transações. Na conexão única, o SQLite trata como parte da transação aberta qualquer comando que chegue por ela. Uma leitura avulsa veria dados ainda não confirmados, e uma gravação avulsa (ex.: anonimizar um cliente) seria desfeita pelo `ROLLBACK` de outra requisição, depois de já ter respondido 200. O código que já está dentro da transação usa a conexão direto: se entrasse na fila, esperaria a si mesmo.

```javascript
// src/models/database.js
const { AsyncLocalStorage } = require('node:async_hooks');

class Database {
  constructor(conexao) { this.conexao = conexao; this.fila = Promise.resolve(); this.contexto = new AsyncLocalStorage(); }

  // run/get/all públicos: fora de transação, entram na fila; dentro, executam direto
  run(sql, params = []) { return this.#executar(() => this.#run(sql, params)); }
  get(sql, params = []) { return this.#executar(() => this.#get(sql, params)); }
  all(sql, params = []) { return this.#executar(() => this.#all(sql, params)); }

  transacao(trabalho) {
    if (this.contexto.getStore()) return trabalho();          // já dentro: junta-se a ela
    return this.#enfileirar(() => this.contexto.run(true, async () => {
      await this.#run('BEGIN');
      try { const r = await trabalho(); await this.#run('COMMIT'); return r; }
      catch (err) { await this.#run('ROLLBACK'); throw err; }
    }));
  }

  #executar(op) { return this.contexto.getStore() ? op() : this.#enfileirar(op); }
  #enfileirar(op) {
    const execucao = this.fila.then(op);
    this.fila = execucao.catch(() => {});   // a fila continua mesmo se esta operação falhar
    return execucao;
  }
  // Acesso direto à conexão (promisificado, como na T14)
  #run(sql, params) {
    return new Promise((resolve, reject) => this.conexao.run(sql, params, function aoTerminar(err) {
      if (err) reject(err); else resolve({ lastID: this.lastID, changes: this.changes });
    }));
  }
  #get(sql, params) {
    return new Promise((resolve, reject) => this.conexao.get(sql, params, (err, linha) => (err ? reject(err) : resolve(linha))));
  }
  #all(sql, params) {
    return new Promise((resolve, reject) => this.conexao.all(sql, params, (err, linhas) => (err ? reject(err) : resolve(linhas))));
  }
}

// controller
const reservaId = await db.transacao(async () => {
  const { changes } = await db.run('UPDATE eventos SET vagas = vagas - ? WHERE id = ? AND vagas >= ?', [qtd, eventoId, qtd]);
  if (changes === 0) throw new AppError('Sem vagas para o evento', 400);
  const { lastID } = await db.run('INSERT INTO reservas (cliente_id, evento_id, quantidade) VALUES (?, ?, ?)', [clienteId, eventoId, qtd]);
  await db.run('INSERT INTO pagamentos (reserva_id, valor, status) VALUES (?, ?, ?)', [lastID, valor, 'PAGO']);
  return lastID;
});
```

**Falso sucesso:**

- **UPDATE/DELETE:** confira `rowcount`/`changes`. Se for 0, lance `NotFoundError` (404) e liste a mudança, se o original respondia 200.
- **DELETE de pai:** apague ou trate os filhos na mesma transação, ou recuse com 409, conforme a regra visível no código.
- **Efeito prometido:** se a mensagem ou o log original promete um efeito (ex.: "estornar"), implemente o efeito e liste a mudança.

**Como testar a fila:** suspenda uma transação no meio (um `await` com espera antes de lançar um erro), faça uma leitura e uma gravação avulsas nesse intervalo e confira, depois do `ROLLBACK`, que a leitura não viu o dado provisório e que a gravação avulsa persistiu.

---

## T10 Eliminar N+1 com JOIN, carregamento antecipado ou agregação (AP-13)

**SQL manual: uma consulta com JOIN, agrupada em memória**

```python
# Antes: 1 + N + N*M consultas
for reserva in reservas:
    for linha in linhas_da_reserva(reserva["id"]):
        titulo = buscar_evento(linha["evento_id"])["titulo"]

# Depois: 1 consulta
rows = db.execute("""
    SELECT r.id, r.cliente_id, r.status,
           l.evento_id, l.quantidade, l.preco_unitario, e.titulo AS evento_titulo
    FROM reservas r
    LEFT JOIN linhas_reserva l ON l.reserva_id = r.id
    LEFT JOIN eventos e ON e.id = l.evento_id
    ORDER BY r.id, l.id
""").fetchall()
# agrupe por r.id preservando a ordem e o formato de saída originais
```

**SQLAlchemy:** carregamento antecipado, contagem por coleção e agregação.

```python
from sqlalchemy.orm import joinedload, selectinload

# relação muitos-para-um usada em laço
reservas = db.session.execute(
    db.select(Reserva).options(joinedload(Reserva.cliente), joinedload(Reserva.evento))
).scalars().all()

# coleção contada por item (ex.: len(cliente.reservas) dentro de um laço)
clientes = db.session.execute(
    db.select(Cliente).options(selectinload(Cliente.reservas))
).scalars().all()
# ou só a contagem, numa consulta
contagem = dict(db.session.execute(
    db.select(Reserva.cliente_id, db.func.count()).group_by(Reserva.cliente_id)).all())

# várias contagens por status: uma consulta com GROUP BY
por_status = dict(db.session.execute(
    db.select(Reserva.status, db.func.count()).group_by(Reserva.status)).all())
```

**Ordem:** se o original devolvia uma ordem não determinística, use `ORDER BY` estável e registre a mudança.

---

## T11 Validar a entrada no Controller (AP-14)

```python
# Antes: o valor vai direto para o cálculo e para o banco
quantidade = item["quantidade"]       # -3 ou "abc" passam
total += preco * quantidade

# Depois (src/controllers/validation.py)
from src.errors import AppError

def exigir_numero(dados, campo, minimo=None):
    valor = dados.get(campo)
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise AppError(f"{campo} deve ser numérico", status=400)
    if minimo is not None and valor < minimo:
        raise AppError(f"{campo} deve ser maior ou igual a {minimo}", status=400)
    return valor

# uso no controller
for item in itens:
    exigir_numero(item, "quantidade", minimo=1)
```

**Regras:**

- Use a mesma mensagem e o mesmo status que o original já usava para casos parecidos.
- Valide formato (e-mail, cor `#RRGGBB`) quando já existe um validador no projeto ou quando o campo tem formato óbvio pelo schema.
- No JSON ausente ou inválido, use `request.get_json(silent=True)` e responda 400, nunca 415 ou 500.
- **Id de referência** (`cliente_id`, `evento_id` no corpo): aceite só inteiro positivo, ou texto só de dígitos. **Nunca converta com `int(valor)` ou `Number(valor)` sem checar o tipo:** `int(1.5)` e `int(True)` dão 1, e o registro fica vinculado a outro cliente. Fração, booleano, zero e negativo respondem 400 sem gravar. Acima do maior inteiro do banco (`2**63-1` no SQLite) também é 400, e texto de dígitos longo demais para converter (Python recusa mais de 4.300 dígitos com `ValueError`) responde 400, nunca 500. Inteiro válido que não existe continua 404, e `null` só desfaz o vínculo onde o original permitia.
- **Texto que não cabe em UTF-8:** o JSON aceita um surrogate isolado (`"a\ud800b"`), que estoura na gravação ou no hash da senha com 500. Recuse-o com 400 em todo validador de texto e no login. Em Python, `valor.encode("utf-8")` lança `UnicodeEncodeError`; em Node, use `!texto.isWellFormed()`. Acentos e emojis continuam válidos.

---

## T12 Erros de domínio e handler central (AP-15, AP-19)

```python
# Antes: o mesmo bloco em cada handler, devolvendo detalhes internos
try:
    ...
except Exception as e:
    return jsonify({"erro": str(e)}), 500
```

**Flask:** os erros ficam num módulo neutro, que models e controllers podem importar sem violar a regra de dependência.

```python
# src/errors.py
class AppError(Exception):
    status = 400
    def __init__(self, mensagem, status=None, **extras):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.status = status or self.status
        self.extras = extras  # campos adicionais que o corpo de erro original trazia

class ValidationError(AppError): status = 400
class UnauthorizedError(AppError): status = 401
class NotFoundError(AppError): status = 404
class ConflictError(AppError): status = 409

# src/middlewares/error_handler.py
import logging
from flask import jsonify
from werkzeug.exceptions import HTTPException
from src.errors import AppError

logger = logging.getLogger(__name__)

def register_error_handlers(app, chave="erro", extras_padrao=None):
    extras_padrao = extras_padrao or {}   # ex.: {"sucesso": False}, se o original sempre mandava

    def corpo(mensagem, extras=None):
        return {chave: mensagem, **extras_padrao, **(extras or {})}

    @app.errorhandler(AppError)
    def _app_error(e):
        return jsonify(corpo(e.mensagem, e.extras)), e.status

    @app.errorhandler(HTTPException)
    def _http(e):
        return jsonify(corpo(e.description)), e.code

    @app.errorhandler(Exception)
    def _inesperado(e):
        logger.exception("Erro inesperado")
        return jsonify(corpo("Erro interno")), 500
```

**Express**

```javascript
// src/errors.js
class AppError extends Error {
  constructor(message, statusCode = 400, extras = {}) { super(message); this.statusCode = statusCode; this.extras = extras; }
}
class UnauthorizedError extends AppError { constructor(m) { super(m, 401); } }
class NotFoundError extends AppError { constructor(m) { super(m, 404); } }
module.exports = { AppError, UnauthorizedError, NotFoundError };

// src/middlewares/errorHandler.js
module.exports = (logger) => (err, req, res, next) => {
  const status = err.statusCode || 500;
  if (status >= 500) logger.error('unhandled', { message: err.message, stack: err.stack });
  res.status(status).json({ error: status >= 500 ? 'Internal Server Error' : err.message, ...(err.extras || {}) });
};
// app.use(errorHandler(logger)) — sempre por último
```

**Contrato:**

- A chave e os campos do corpo de erro seguem a convenção majoritária do projeto (`erro` ou `error`, mais campos fixos como `sucesso: false`).
- Se o original respondia texto puro ou HTML em alguns erros, a troca para JSON é uma mudança de comportamento: liste-a.
- **Unicidade:** consultar antes de gravar não basta, porque duas requisições podem passar pela consulta ao mesmo tempo. Se a coluna tem restrição de unicidade, converta a violação do banco em `ConflictError` (409), na camada de model (`sqlalchemy.exc.IntegrityError` da coluna, ou `SQLITE_CONSTRAINT_UNIQUE` no `sqlite3` do Node). Outras falhas de integridade continuam 500. Se a coluna não tem a restrição, faça a consulta e a gravação na mesma transação com reserva de escrita.

---

## T13 Substituir API obsoleta (AP-17)

```python
# Antes
from datetime import datetime
criado_em = db.Column(db.DateTime, default=datetime.utcnow)
if r.vencimento < datetime.utcnow(): ...
cliente = Cliente.query.get(cliente_id)

# Depois: mantém UTC "naive" no banco, para não mudar o que já está gravado
from datetime import datetime, timezone

def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)

criado_em = db.Column(db.DateTime, default=utcnow)
if r.vencimento < utcnow(): ...
cliente = db.session.get(Cliente, cliente_id)
```

- **Por que `.replace(tzinfo=None)`:** comparar datetime com fuso e sem fuso gera `TypeError`. Como os valores gravados são naive em UTC, o helper mantém o mesmo significado.
- **Node:** `new Buffer(x)` → `Buffer.from(x)`; `url.parse(u)` → `new URL(u)`.
- **Dependência transitiva obsoleta:** recomende atualizar o pacote direto que a puxa. Não force a atualização na Fase 3 se isso exigir mudar o código de quem a usa, e registre como pendência.

---

## T14 Achatar callbacks com async/await (AP-20)

```javascript
// Antes: callbacks aninhados, com erro ignorado em vários níveis
app.post('/api/reservas', (req, res) => {
  db.get('SELECT * FROM eventos WHERE id = ?', [req.body.eventoId], (err, evento) => {
    db.get('SELECT id FROM clientes WHERE email = ?', [req.body.email], (err2, cliente) => {
      db.run('INSERT INTO reservas ...', [...], function (err3) { res.json({ id: this.lastID }); });
    });
  });
});
```

```javascript
// Depois — src/models/database.js: helpers promisificados para sqlite3
function promisify(raw) {
  return {
    run: (sql, params = []) => new Promise((resolve, reject) =>
      raw.run(sql, params, function (err) { err ? reject(err) : resolve({ lastID: this.lastID, changes: this.changes }); })),
    get: (sql, params = []) => new Promise((resolve, reject) =>
      raw.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)))),
    all: (sql, params = []) => new Promise((resolve, reject) =>
      raw.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)))),
  };
}

// src/routes/reserva.routes.js: a rota extrai os dados, chama o controller e responde
const express = require('express');
const asyncHandler = (fn) => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next);

module.exports = (controller) => {
  const router = express.Router();
  router.post('/api/reservas', asyncHandler(async (req, res) => {
    const resultado = await controller.reservar(req.body);   // o controller não recebe req/res
    res.status(200).json(resultado);
  }));
  return router;
};
```

- O Express 4 não captura a rejeição de um handler `async`: o `asyncHandler` encaminha o erro ao middleware de erro (T12).
- O controller é uma instância, chamada dentro da closure. Não passe `controller.metodo` solto, porque o `this` se perde.

---

## T15 Logging com níveis (AP-21)

**Python**

```python
# Antes
print("Reserva criada com ID: " + str(reserva_id))

# Depois
import logging
logger = logging.getLogger(__name__)
logger.info("Reserva criada: id=%s", reserva_id)
# composition root: logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"),
#                                       format="%(asctime)s %(levelname)s %(name)s %(message)s")
```

O formato padrão do `logging` não mostra os campos passados em `extra=`. Ponha os dados na mensagem, como acima, ou configure um formatter que os inclua.

**Node:** sem dependência nova, use um logger mínimo com nível e JSON em `src/config/logger.js`. O único `console.*` que fica no projeto é o deste arquivo.

```javascript
// Antes
console.log('Reserva criada ' + id);

// Depois
const LEVELS = { debug: 10, info: 20, warn: 30, error: 40 };
const min = LEVELS[process.env.LOG_LEVEL || 'info'];
const log = (level) => (msg, data = {}) => {
  if (LEVELS[level] < min) return;
  const line = JSON.stringify({ level, msg, ...data, ts: new Date().toISOString() });
  (level === 'error' ? console.error : console.log)(line);
};
module.exports = { debug: log('debug'), info: log('info'), warn: log('warn'), error: log('error') };
// uso: logger.info('reserva.criada', { reservaId: id });
```

**Regra:** nada de senha, cartão, token ou e-mail completo no log (T03).

---

## T16 Constantes nomeadas, limpeza e nomes (AP-22, AP-23, AP-24)

```python
# Antes
if pontos > 500: nivel = "ouro"
elif pontos > 200: nivel = "prata"
if plano not in ["basico", "plus", "premium"]: ...

# Depois (topo do controller ou src/config/constants.py)
NIVEIS_FIDELIDADE = ((500, "ouro"), (200, "prata"))  # (acima de, nível)
PLANOS_VALIDOS = ("basico", "plus", "premium")

def nivel_para(pontos):
    return next((nivel for limite, nivel in NIVEIS_FIDELIDADE if pontos > limite), "bronze")
```

```javascript
// Antes
let n = req.body.nm; let q = req.body.qt;
if (code.startsWith('9')) { /* ... */ }

// Depois: o contrato (nm, qt) continua; só os nomes internos mudam
const { nm: customerName, qt: quantity } = req.body;
const VIP_CODE_PREFIX = '9'; // regra de negócio nomeada
```

**Limpeza:**

- Remova imports sem uso e código morto, confirmando com `Grep` que não há referência.
- Remova do manifesto as dependências sem import, ou registre a remoção como recomendação se houver dúvida.
- Liste no resumo final tudo o que foi removido.
