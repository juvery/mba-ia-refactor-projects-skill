# Validação da refatoração (Fase 3)

Como provar que a aplicação refatorada sobe e que os endpoints originais continuam respondendo. A validação faz **a mesma sequência de requisições** duas vezes: contra a versão original, antes de qualquer edição, e contra a versão refatorada. Depois compara as respostas.

Os comandos são para `bash`. No Windows, o Claude Code usa o Git Bash.

**Regra de rede:** em teste local, a aplicação sobe **só em `127.0.0.1`, nunca em `0.0.0.0`** nem em todas as interfaces, nas duas rodadas e em qualquer stack. Vale mesmo que o código original fixe outro host ou chame `listen(porta)` sem host. Siga os comandos das seções 7 e 8, que forçam o host sem editar o original, e rode o script **sempre** com `SO_LOCALHOST=1`: ele derruba e aborta a rodada se o servidor escutar em outro endereço.

**Duas armadilhas do ambiente:**

- **Cada chamada da ferramenta Bash é um shell novo.** Variáveis e `export` não passam de uma chamada para a outra. Por isso cada rodada é executada por **um script** (seção 6), numa chamada só, e os caminhos aparecem por extenso em cada comando.
- **No Windows, as ferramentas `Read` e `Write` não entendem caminhos `/tmp/...` do Git Bash.** Use o caminho em formato Windows que o `cygpath -m` devolve (seção 1), ou crie os arquivos pelo próprio bash (heredoc).

## Sumário

1. Pasta de trabalho e cópia de segurança do código
2. Inventário de rotas
3. Plano de requisições
4. Ambiente de execução
5. Isolar os dados do usuário
6. O script de rodada
7. Rodada "antes"
8. Rodada "depois"
9. Comparação
10. Reauditoria estática
11. Limpeza
12. Resumo da Fase 3

---

## 1. Pasta de trabalho e cópia de segurança do código

Crie uma pasta **nova**, fora do projeto, com data e hora no nome, e copie o código-fonte original para ela antes de qualquer edição:

```bash
WORK="${TMPDIR:-/tmp}/refactor-arch-$(basename "$PWD")-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$WORK/before" "$WORK/after" "$WORK/backup-dados" "$WORK/backup-codigo" "$WORK/dados-before" "$WORK/dados-after"
tar --exclude=node_modules --exclude=.venv --exclude=venv --exclude=__pycache__ \
    --exclude='*.db' --exclude='*.sqlite' --exclude='*.sqlite3' --exclude=instance \
    -cf - . | tar -xf - -C "$WORK/backup-codigo"
echo "$WORK"; cygpath -m "$WORK" 2>/dev/null || true
```

- Anote os dois caminhos impressos: o do bash e o do Windows. Os comandos seguintes usam esses caminhos por extenso.
- Confira também, com `git status --short -- .`, se o projeto tinha alterações não commitadas antes da Fase 3. Elas estão preservadas em `backup-codigo`. Cite-as no resumo final.

## 2. Inventário de rotas

Extraia do código **original**, antes de editar, todas as rotas:

- **Flask:** `@app.route(...)`, `@<bp>.route(...)`, `app.add_url_rule(...)`, com `methods=` (o padrão é `GET`) e o `url_prefix` do `Blueprint`/`register_blueprint`.
- **Express:** `app.get/post/put/patch/delete(...)`, `router.<método>(...)` e o prefixo de `app.use('/prefixo', router)`.
- **Outras stacks:** o equivalente do roteador.

Grave em `<WORK>/routes.tsv`, uma linha por rota: `MÉTODO<TAB>CAMINHO<TAB>arquivo:linha`. Esses são os "endpoints originais" que precisam continuar respondendo.

## 3. Plano de requisições

Grave `<WORK>/plan.tsv` com **pelo menos uma chamada por rota do inventário**, na ordem de execução. As colunas são separadas por TAB, e linhas que começam com `#` são ignoradas:

```
N	MÉTODO	CAMINHO	CORPO_JSON_OU_-	ADMIN
01	GET	/eventos	-	nao
02	POST	/eventos	{"titulo": "Evento teste", "vagas": 10}	nao
```

- **Dados válidos:** tire-os do próprio projeto, das seeds, dos dados iniciais, das validações e dos exemplos (`*.http`, README). Para e-mails novos, use domínios de teste (`exemplo.com`).
- **Ids:** como as rodadas partem do mesmo estado inicial, os ids gerados são previsíveis pela ordem do plano. Use-os nas chamadas seguintes.
- **Ordem:**
  1. leituras;
  2. criações;
  3. atualizações;
  4. erros esperados (404 de id inexistente, 400 de campo obrigatório ausente);
  5. exclusões;
  6. por último, rotas destrutivas globais (reset).
- **Rotas administrativas** (as do AP-05): use `ADMIN` = `sim`. Na rodada "depois", elas recebem o token e, em seguida, são chamadas sem ele.
- **Alterações protegidas pela T05** (papel, senha ou situação de uma conta existente): também `ADMIN` = `sim`, uma linha para cada campo. Sem o token, a rodada "depois" espera 401.
  - A repetição sem token reenvia o mesmo corpo **depois** da chamada com token. Papel e situação já estarão com o valor gravado, e a alteração vira um no-op que pode responder 200 sem provar nada. Por isso, logo depois de cada linha que muda papel ou situação, ponha outra linha `ADMIN` = `sim` que devolve o valor original. A repetição sem token da primeira encontra o valor original e precisa dar 401. A da segunda é um no-op, e o 200 dela é esperado: registre-o assim na validação.
  - A senha muda a cada chamada, então a repetição sem token dela sempre precisa dar 401.
  - No cadastro com papel privilegiado, a repetição sem token encontra o e-mail já gravado. Ela precisa dar 401, e não 409: a autorização é checada antes do e-mail repetido (T05).
- **Findings de validação:** inclua a chamada que dispara cada um (por exemplo, um valor negativo). Ela deve mudar de comportamento, e a mudança vai para a lista do resumo.
- **Banco remoto** (URL de servidor, não arquivo local): não ponha no plano chamadas que alteram ou apagam dados. Valide o boot e as leituras, e registre a limitação no resumo.

## 4. Ambiente de execução

Prepare as dependências **dentro do projeto**, no lugar que o ecossistema usa:

- **Python:**
  - Reutilize `.venv/` se já existir; senão, crie com `python -m venv .venv` (no Windows, `py -3 -m venv .venv` se `python` não existir).
  - O interpretador fica em `.venv/Scripts/python.exe` no Windows e em `.venv/bin/python` no Linux e no macOS. **Esse é o interpretador do comando de execução nas rodadas.** Exemplo: `.venv/Scripts/python.exe app.py`, e não `python app.py`.
  - Instale: `<interpretador> -m pip install -r requirements.txt`.
- **Node:** use `npm ci` se houver `package-lock.json`; senão, `npm install`.
- **Antes de criar:** confira se `.venv/` ou `node_modules/` estão no `.gitignore`. Se não estiverem, avise no resumo para que não entrem num commit.

## 5. Isolar os dados do usuário

As duas rodadas partem do mesmo estado inicial, sem destruir dados existentes. Seed, reset e as próprias rodadas gravam no banco: **nenhuma escrita acontece antes de você comprovar que o banco efetivo é descartável.**

**Primeiro, descubra para onde a configuração aponta.** O banco pode estar fora da pasta do projeto:

- procure no código as variáveis de banco que ele lê (`DATABASE_URL`, `DATABASE_PATH`, `DB_PATH`, `SQLALCHEMY_DATABASE_URI`, `MONGO_URL` e semelhantes), nas duas versões: a original e a refatorada, que pode passar a ler variáveis novas;
- confira se elas estão definidas no ambiente (`env | grep -iE 'database|db_|sqlite|mongo'`) ou num `.env` do projeto. **Não imprima valores com senha**: mostre só o nome da variável e o tipo de banco;
- confira os arquivos que o código abre por caminho absoluto ou relativo a outra pasta.

**Depois, force bancos descartáveis em toda execução**, na mesma linha do comando (seed, rodada "antes" e rodada "depois"):

- SQLite por URL ou caminho: aponte cada variável para um arquivo **novo** em `<WORK>/dados-<rodada>/` (as pastas são criadas na seção 1), com caminho absoluto. No Windows, use o formato do `cygpath -m`: `DATABASE_URL="sqlite:///C:/.../dados-after/app.db"`. No Linux e no macOS, o caminho absoluto já começa com `/`, e a URL fica com quatro barras: `DATABASE_URL="sqlite:////tmp/.../dados-after/app.db"`. Antes de cada rodada, apague o arquivo da rodada anterior nessa pasta. Variável definida na linha do comando prevalece sobre o `.env` (o `load_dotenv` e o `dotenv` do Node não sobrescrevem o ambiente).
- Banco em memória disponível por variável: use-o. Exemplo: `DB_PATH=:memory:` no Express.
- Banco em servidor (PostgreSQL, MySQL, MongoDB) ou caminho que você não consegue redirecionar: **não rode seed, reset nem rodadas**. Pare e informe o usuário, com o motivo. A validação vira só "a aplicação sobe", sem requisições que gravam.

**Antes do primeiro seed ou rodada, confirme o banco efetivo:** ele está em `<WORK>`, em memória, ou dentro do projeto com backup confirmado (passos abaixo). Se não for possível comprovar, não faça nenhuma escrita.

Para os arquivos de dados que o código original cria dentro do projeto:

1. **Liste** os arquivos de dados locais do projeto: `*.db`, `*.sqlite`, `*.sqlite3` e `instance/`.
2. **Mova** os que existirem para `<WORK>/backup-dados/`, preservando o caminho relativo, com `mv -n`. Assim nada sobrescreve um backup.
3. **Confira** que cada arquivo chegou ao backup antes de seguir. Nunca apague um arquivo de dados que não tenha cópia confirmada.
4. **Antes de cada rodada**, apague só os arquivos de dados que a rodada anterior criou. Eles não estão no backup e foram gerados pela validação.
5. **Preparação documentada:** se o projeto tem um passo de preparação, rode antes de cada rodada com o interpretador da seção 4 e **as mesmas variáveis de banco descartável da rodada**. Exemplo: um script de seed indicado no README.
6. **No fim** (seção 11), devolva os arquivos do backup aos lugares originais.

Banco em memória não precisa de nada disso: o reinício do processo já limpa.

## 6. O script de rodada

Crie `<WORK>/rodada.sh` **uma vez**, pelo bash (heredoc com `'EOF'`, para não expandir variáveis):

```bash
#!/usr/bin/env bash
# uso: bash rodada.sh <WORK> <before|after> <porta> <comando de execução...>
# Na rodada after, exporte ADMIN_TOKEN na mesma linha de comando.
# SO_LOCALHOST=1 (obrigatório em toda rodada): aborta se o servidor não escutar só em 127.0.0.1.
set -u
WORK="$1"; RODADA="$2"; PORTA="$3"; shift 3
DIR="$WORK/$RODADA"; mkdir -p "$DIR"; : > "$DIR/results.tsv"; : > "$DIR/results-noauth.tsv"

listener_pid() {
  case "$(uname -s)" in
    MINGW*|MSYS*|CYGWIN*) netstat -ano | tr -d '\r' |
      awk -v p=":$PORTA" '$1=="TCP" && $2 ~ (p "$") && $4=="LISTENING" {print $5; exit}' ;;
    *) lsof -ti "tcp:$PORTA" -sTCP:LISTEN 2>/dev/null | head -1 ;;
  esac
}
listener_addr() {  # endereço local em que a porta está escutando (ex.: 127.0.0.1:5000)
  case "$(uname -s)" in
    MINGW*|MSYS*|CYGWIN*) netstat -ano | tr -d '\r' |
      awk -v p=":$PORTA" '$1=="TCP" && $2 ~ (p "$") && $4=="LISTENING" {print $2}' ;;
    *) lsof -nP -iTCP:"$PORTA" -sTCP:LISTEN 2>/dev/null | awk 'NR>1 {print $9}' ;;
  esac
}
raiz_nativa() {  # PID nativo do processo iniciado; no Git Bash, o $! não é o PID do Windows
  case "$(uname -s)" in
    MINGW*|MSYS*|CYGWIN*) for _ in 1 2 3 4 5; do cat "/proc/$INICIADO/winpid" 2>/dev/null && return; sleep 0.2; done ;;
    *) echo "$INICIADO" ;;
  esac
}
processos() {  # uma linha "pid pid_do_pai" por processo
  case "$(uname -s)" in
    MINGW*|MSYS*|CYGWIN*) powershell.exe -NoProfile -Command \
      'Get-CimInstance Win32_Process | ForEach-Object { "$($_.ProcessId) $($_.ParentProcessId)" }' | tr -d '\r' ;;
    *) ps -A -o pid= -o ppid= ;;
  esac
}
pertence() {  # verdadeiro se o PID $1 é o processo iniciado ou um descendente dele
  [ -n "$1" ] && [ -n "$RAIZ" ] || return 1
  processos | awk -v alvo="$1" -v raiz="$RAIZ" '{ pai[$1] = $2 }
    END { p = alvo; for (i = 0; i < 50 && p != "" && p != 0; i++) { if (p == raiz) exit 0; p = pai[p] } exit 1 }'
}
encerrar_iniciado() {  # encerra só a árvore do processo iniciado, e só se ele ainda existe
  kill -0 "$INICIADO" 2>/dev/null || return 0
  case "$(uname -s)" in
    MINGW*|MSYS*|CYGWIN*) taskkill //PID "$RAIZ" //F //T >/dev/null 2>&1 ;;
    *) [ -n "${SERVIDOR:-}" ] && pertence "$SERVIDOR" && kill "$SERVIDOR" 2>/dev/null; kill "$INICIADO" 2>/dev/null ;;
  esac
}
chamar() {  # $1=saída, $2=N, $3=método, $4=caminho, $5=corpo, $6=usar token (sim|nao), $7=sufixo do .body
  local args=(-s -o "$DIR/$2$7.body" -w "$2\t$3\t$4\t%{http_code}\t%{content_type}\n" -X "$3")
  if [ "$5" != "-" ]; then
    printf '%s' "$5" > "$DIR/$2.req.json"
    args+=(-H "Content-Type: application/json" --data-binary "@$DIR/$2.req.json")
  fi
  if [ "$6" = "sim" ] && [ -n "${ADMIN_TOKEN:-}" ]; then args+=(-H "Authorization: Bearer $ADMIN_TOKEN"); fi
  curl "${args[@]}" "http://127.0.0.1:$PORTA$4" >> "$1"
}

if [ -n "$(listener_pid)" ]; then echo "ABORTADO: a porta $PORTA já está em uso por outro processo"; exit 2; fi
PYTHONUNBUFFERED=1 "$@" > "$DIR/server.log" 2>&1 &
INICIADO=$!; RAIZ="$(raiz_nativa)"   # referência do processo iniciado aqui
for _ in $(seq 1 60); do
  [ -n "$(listener_pid)" ] && break
  kill -0 "$INICIADO" 2>/dev/null || break   # o processo terminou: não adianta esperar
  sleep 0.5
done
SERVIDOR="$(listener_pid)"
if [ -z "$SERVIDOR" ]; then echo "FALHA NO BOOT"; tail -40 "$DIR/server.log"; encerrar_iniciado; exit 3; fi
if ! pertence "$SERVIDOR"; then  # a porta está com outro processo: não envie requisições nem encerre esse processo
  echo "ABORTADO: a porta $PORTA está com o processo $SERVIDOR, que não é o processo iniciado nem filho dele"
  tail -40 "$DIR/server.log"; encerrar_iniciado; exit 5
fi
if [ "${SO_LOCALHOST:-0}" = "1" ] && listener_addr | grep -qv '^127\.0\.0\.1:'; then
  echo "ABORTADO: o servidor escuta em $(listener_addr | tr '\n' ' ')— em teste local ele deve subir só em 127.0.0.1"
  encerrar_iniciado; exit 4
fi

while IFS=$'\t' read -r N METODO CAMINHO CORPO ADMIN || [ -n "$N" ]; do
  ADMIN="${ADMIN%$'\r'}"; CORPO="${CORPO%$'\r'}"
  case "$N" in ''|\#*|N) continue ;; esac
  chamar "$DIR/results.tsv" "$N" "$METODO" "$CAMINHO" "$CORPO" "$ADMIN" ""
done < "$WORK/plan.tsv"

if [ "$RODADA" = "after" ]; then  # rotas admin sem token: esperado 401
  while IFS=$'\t' read -r N METODO CAMINHO CORPO ADMIN || [ -n "$N" ]; do
  ADMIN="${ADMIN%$'\r'}"; CORPO="${CORPO%$'\r'}"
    case "$N" in ''|\#*|N) continue ;; esac
    [ "$ADMIN" = "sim" ] && chamar "$DIR/results-noauth.tsv" "$N" "$METODO" "$CAMINHO" "$CORPO" "nao" "-noauth"
  done < "$WORK/plan.tsv"
fi

encerrar_iniciado   # no Windows, o taskkill //T leva junto os processos filhos
for _ in $(seq 1 20); do [ -z "$(listener_pid)" ] && break; sleep 0.5; done
RESTANTE="$(listener_pid)"
if [ -z "$RESTANTE" ]; then echo "OK: rodada $RODADA concluída; porta $PORTA livre"
elif pertence "$RESTANTE"; then encerrar_iniciado; echo "ATENÇÃO: o processo iniciado precisou de um segundo encerramento"
else echo "ATENÇÃO: a porta $PORTA está com o processo $RESTANTE, que não pertence à rodada. Nada foi encerrado: confira e informe o usuário"
fi
```

- O script **aborta** se a porta já estiver ocupada antes do boot. Assim ele nunca confunde outro servidor com a aplicação, nem encerra um processo do usuário.
- Ele guarda a referência do processo que iniciou (`$!` e, no Git Bash, o PID do Windows em `/proc/<pid>/winpid`). Antes da primeira requisição, confere pela cadeia de processos pais que quem escuta na porta é esse processo ou um filho dele. Se não for, a rodada aborta sem usar a porta e sem encerrar o processo que está nela.
- Só encerra a árvore do processo que iniciou, e só enquanto ele existe. Se no fim a porta estiver com um processo que não pertence à rodada, avisa e não encerra nada.
- **Porta:** é a do original. Se estiver ocupada por outro programa, pare e informe o usuário. Não encerre o processo dele.

## 7. Rodada "antes"

Rode com o código **original**, logo depois do `y` e antes de qualquer edição. Ligue os avisos de API obsoleta:

```bash
# Flask (Windows): pela CLI do Flask, que ignora o app.run(host="0.0.0.0", debug=True) do bloco __main__
SO_LOCALHOST=1 bash "<WORK>/rodada.sh" "<WORK>" before <porta> \
  .venv/Scripts/python.exe -W default -m flask --app <módulo de entrada> run --host 127.0.0.1 --port <porta> --no-reload --no-debugger
# Node: pré-carrega <WORK>/localhost-only.js, que força 127.0.0.1 no listen do original
SO_LOCALHOST=1 bash "<WORK>/rodada.sh" "<WORK>" before <porta> \
  node -r "$(cygpath -m "<WORK>" 2>/dev/null || echo "<WORK>")/localhost-only.js" --trace-deprecation <arquivo de entrada>
```

- **Banco:** acrescente na mesma linha as variáveis de banco descartável da seção 5, apontando para `<WORK>/dados-before/`. Se o código original fixa o caminho do banco sem ler variável, o backup da seção 5 é o que protege os dados.

- **Node:** crie `<WORK>/localhost-only.js` uma vez, pelo bash (heredoc com `'EOF'`), com este conteúdo:

```javascript
// Pré-carregado com `node -r`: o servidor do projeto escuta só em 127.0.0.1, sem editar o código original.
const net = require('net');
const listenOriginal = net.Server.prototype.listen;
net.Server.prototype.listen = function (...args) {
  if (typeof args[0] === 'number' || (typeof args[0] === 'string' && /^\d+$/.test(args[0]))) {
    if (args.length === 1 || typeof args[1] === 'function') args.splice(1, 0, '127.0.0.1');
    else if (typeof args[1] === 'string') args[1] = '127.0.0.1';
  } else if (args[0] && typeof args[0] === 'object' && 'port' in args[0]) {
    args[0] = { ...args[0], host: '127.0.0.1' };
  }
  return listenOriginal.apply(this, args);
};
```

  `<arquivo de entrada>` é o arquivo que o `scripts.start` executa (ex.: `src/app.js`). No Windows, o caminho do `-r` vai no formato do `cygpath -m`, porque o `node` não entende caminhos `/tmp/...` do Git Bash.

- **Flask:** `<módulo de entrada>` é o arquivo de entrada sem `.py` (ex.: `app`), e ele precisa expor `app` ou `create_app`. Se o bloco `__main__` original fizer alguma inicialização além do `app.run`, confira se ela também acontece na importação ou na primeira requisição. Se não acontecer, chame a mesma inicialização num lançador mínimo em `<WORK>` que importa o módulo e roda `app.run(host="127.0.0.1", port=<porta>, debug=False, use_reloader=False)`. Nunca edite o original para isso.

- Procure `DeprecationWarning`/`LegacyAPIWarning` no `before/server.log`. Se aparecer uma API obsoleta que o relatório não tinha, ela entra em "Additional findings" no resumo e é corrigida também.
- Se o original **não subir**, registre o fato. A comparação passa a ser só "a refatorada sobe e responde ao plano", e o fato vai para o resumo.

## 8. Rodada "depois"

Rode com o código refatorado e um token **de teste**, nunca um segredo real, na mesma linha do comando:

```bash
# Flask: o comando de execução real, com host e debug vindos da configuração refatorada
ADMIN_TOKEN=refactor-arch-validation HOST=127.0.0.1 DEBUG=false SO_LOCALHOST=1 \
  bash "<WORK>/rodada.sh" "<WORK>" after <porta> .venv/Scripts/python.exe app.py
# Node: o comando do scripts.start, com o host vindo da configuração refatorada
ADMIN_TOKEN=refactor-arch-validation HOST=127.0.0.1 SO_LOCALHOST=1 \
  bash "<WORK>/rodada.sh" "<WORK>" after <porta> node <arquivo de entrada>
```

- A rodada "depois" usa o comando de execução original (`python app.py`), para provar que ele continua funcionando. O `SO_LOCALHOST=1` confirma que a configuração refatorada respeita o host `127.0.0.1`. Por isso, na rodada "depois", não use o `localhost-only.js`: o `listen` refatorado precisa receber o host da configuração (`app.listen(config.port, config.host)`).

- **Banco:** acrescente na mesma linha as variáveis de banco descartável da seção 5, apontando para `<WORK>/dados-after/`. O código refatorado costuma ler o banco de variável ou de `.env`: sem isso, a rodada pode gravar no banco que o `.env` do usuário indica.
- O script repete o plano, envia o token nas linhas `ADMIN=sim` e, no fim, chama essas rotas **sem** o token. O resultado vai para `results-noauth.tsv`, e o esperado é 401.
- Leia o `after/server.log` e confirme que não há exceção nem traceback.
- Antes da rodada, refaça os passos 4 e 5 da seção 5: apague os dados da rodada anterior e rode a preparação.
- Antes da rodada, faça o teste de boot do passo 4 da Fase 3 (`SKILL.md`), numa chamada de ferramenta só dele, sem a rodada no mesmo comando. Se ele falhar, corrija antes de rodar.

## 9. Comparação

Compare `before/results.tsv` com `after/results.tsv` e os `.body` de cada linha:

| Aspecto | Regra |
|---|---|
| Status HTTP | deve ser igual |
| Tipo de conteúdo | a família deve ser igual (JSON com JSON, texto com texto) |
| Estrutura JSON | mesmo conjunto de chaves no objeto principal e no primeiro elemento das listas |
| Valores | iguais, exceto campos voláteis: datas e horas geradas, ids gerados, hashes de senha |
| Listas | se a ordem original não era determinística, compare como conjunto |

**Toda diferença precisa estar em uma de duas categorias:**

1. **Mudança intencional:** corrige um finding e está em "Behavior changes" no resumo, com o ID do finding. Exemplos: campo de senha removido da resposta (AP-03), 400 para valor negativo (AP-14), 401 sem token (AP-05), erro em JSON em vez de texto (AP-19).
2. **Regressão:** corrija o código e repita a rodada "depois". Não encerre a Fase 3 com regressão aberta.

Mostre a comparação como uma tabela curta: `N | método caminho | antes | depois | resultado (igual / mudança intencional AP-xx)`.

## 10. Reauditoria estática

Para cada finding do relatório, procure de novo os sinais do catálogo no código refatorado (`Grep`) e classifique cada um como **resolvido** ou **pendente**, com o motivo da pendência (depende de decisão de produto ou exige dependência nova).

**Ocorrências aceitas, que não contam como pendência:**

- f-string ou concatenação que só junta cláusulas SQL fixas, com os valores em parâmetros (T01);
- `console.log`/`console.error` dentro do módulo de logger (T15);
- valores padrão não sensíveis em `config/` (porta, host local).

A linha "Zero anti-patterns remaining" só leva ✓ se não houver pendência. Se houver, use ✗ e liste.

## 11. Limpeza

- Confirme que a porta ficou livre: o script informa ao final de cada rodada.
- Apague os arquivos de dados criados pelas rodadas e devolva os do backup com `mv -n`. Confira que voltaram.
- **Exemplos do projeto:** se uma mudança de comportamento invalida arquivos de exemplo que o projeto traz (`*.http`, coleções, exemplos de README), atualize-os. Exemplo: acrescentar o cabeçalho `Authorization` nas rotas que passaram a exigir token.
- Mantenha `<WORK>` para consulta e informe o caminho no resumo.
- Não faça commit: o usuário revisa e commita.

## 12. Resumo da Fase 3

Imprima neste formato, com rótulos em inglês e conteúdo em português:

```
================================
PHASE 3: REFACTORING COMPLETE
================================
## New Project Structure
<árvore dos diretórios e arquivos da aplicação refatorada, sem .venv/node_modules>

## Behavior changes
- <método caminho>: <antes> → <depois> (<AP-xx>)

## Validation
  ✓ Application boots without errors
  ✓ All endpoints respond correctly (<n>/<n> calls match or are intentional changes)
  ✓ Admin endpoints return 401 without token
  ✓|✗ Zero anti-patterns remaining

## Additional findings
- <API obsoleta vista só em execução, ou "None">

## Pending
- <finding> — <motivo>

## How to run
<comando de execução> (variáveis em .env.example)
Validation artifacts: <caminho de WORK>
================================
```

Use ✗ em qualquer item que não foi atingido e explique logo abaixo. Nunca marque ✓ sem ter executado a verificação correspondente.
