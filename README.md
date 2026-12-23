# Skill `refactor-arch`: auditoria e refatoração arquitetural automatizada

Entrega do desafio "Skill de Auditoria e Refatoração Arquitetural" do MBA em Engenharia de Software com IA (Full Cycle). O enunciado original está no [repositório base](https://github.com/devfullcycle/mba-ia-refactor-projects-skill).

O repositório tem três APIs legadas com problemas de arquitetura, segurança e qualidade:

- `code-smells-project/`: e-commerce em Python/Flask, sem separação de camadas;
- `ecommerce-api-legacy/`: plataforma de cursos com checkout, em Node.js/Express;
- `task-manager-api/`: gerenciador de tarefas em Python/Flask, com alguma organização em camadas.

A skill `refactor-arch` analisa um projeto, audita o código contra um catálogo de anti-patterns, pede confirmação e refatora o projeto para MVC, validando que a aplicação continua funcionando.

## Análise Manual

Antes de escrever a skill, as três APIs foram lidas arquivo por arquivo e executadas como estavam, só em `127.0.0.1`. Cada rota recebeu uma sequência fixa de requisições, com casos de sucesso e de erro, e as respostas foram gravadas para comparar com o resultado da refatoração. Alguns problemas foram confirmados com requisições feitas para isso; a coluna "Evidência" diz qual foi o caso.

As linhas citadas são as do código original, no commit `6d1ce62`. A severidade segue a escala do enunciado:

- **CRITICAL:** falha grave de segurança ou de arquitetura;
- **HIGH:** violação forte de MVC ou de SOLID;
- **MEDIUM:** duplicação, desempenho ou validação ausente;
- **LOW:** legibilidade, nomes e números mágicos.

### Projeto 1: `code-smells-project` (Python/Flask)

Resumo: CRITICAL 3 · HIGH 1 · MEDIUM 2 · LOW 2

| # | Severidade | Problema | Onde | Evidência |
|---|---|---|---|---|
| 1 | CRITICAL | SQL Injection: as queries são montadas por concatenação de strings, inclusive a do login | `models.py:28`, `47-49`, `57-61`, `68`, `92`, `109-111`, `126-129`, `140`, `149-151`, `155-166`, `174`, `188`, `192`, `220`, `224`, `280`, `289-297` | `POST /login` com e-mail `' OR '1'='1' --` e senha qualquer devolveu 200 e os dados do **Admin** |
| 2 | CRITICAL | Rotas administrativas sem autenticação: `POST /admin/query` executa qualquer SQL recebido e `POST /admin/reset-db` apaga todas as tabelas | `app.py:47-57`, `59-78` | as duas responderam 200; depois do reset, o `/health` mostrou zero registros |
| 3 | CRITICAL | `SECRET_KEY` fixa no código e devolvida pelo endpoint público `/health`, junto com `debug: true` | `app.py:7`, `controllers.py:285-289` | `GET /health` devolveu `"secret_key": "minha-chave-super-secreta-123"` |
| 4 | HIGH | Criação de pedido sem transação: o estoque é conferido, o pedido é inserido e o estoque é baixado em passos separados, sem rollback, sobre uma conexão compartilhada | `models.py:139-168`, `database.py:4-10` | leitura do código |
| 5 | MEDIUM | Quantidade do item não é validada: um pedido com quantidade negativa aumenta o estoque e gera total negativo | `controllers.py:195-201`, `models.py:144-146`, `163-166` | pedido com quantidade −5 devolveu 201 com total −449,5; o estoque do produto passou de 50 para 55 |
| 6 | MEDIUM | Queries N+1 nas listagens de pedidos: uma query por pedido e mais uma por item | `models.py:171-201`, `203-233` | leitura do código |
| 7 | LOW | `print` no lugar de log, inclusive com o e-mail do usuário | `controllers.py:8`, `11`, `57`, `61`, `106`, `161`, `179`, `182`, `208-210`, `219`, `248`, `250`; `app.py:56`, `83-86` | leitura do código |
| 8 | LOW | Números e listas mágicos no meio do código: faixas de desconto, limites do nome, categorias e status válidos | `models.py:256-262`, `controllers.py:47-54`, `242` | leitura do código |

Por que cada um importa:

1. Com a injeção, qualquer pessoa entra como administrador sem senha e consegue ler ou alterar o banco. Basta uma query parametrizada para fechar.
2. Uma única requisição anônima apaga ou altera o banco inteiro. Essas rotas não deveriam estar expostas, nem com autenticação.
3. A chave que assina sessões fica no repositório e é entregue a quem chamar o `/health`. Configuração e segredos precisam vir do ambiente.
4. Duas compras simultâneas podem vender o mesmo estoque, e uma falha no meio deixa um pedido sem itens. Como a conexão é global, o `commit` de outra requisição pode gravar esse trabalho pela metade.
5. Com uma regra de negócio básica ausente, o cliente "fabrica" estoque e cria pedidos de valor negativo, que entram no faturamento.
6. O número de queries cresce com pedidos × itens, e a listagem fica mais lenta à medida que a loja vende.
7. Sem nível, formato nem destino, o log não serve para operação, e dado pessoal vai parar no console.
8. As regras de desconto e de validação ficam escondidas em números soltos. Mudar uma delas exige caçar valores pelo código.

### Projeto 2: `ecommerce-api-legacy` (Node.js/Express)

Resumo: CRITICAL 3 · HIGH 1 · MEDIUM 2 · LOW 2

| # | Severidade | Problema | Onde | Evidência |
|---|---|---|---|---|
| 1 | CRITICAL | Credenciais de produção no código: senha do banco, chave `pk_live_` do gateway de pagamento e usuário SMTP | `src/utils.js:1-7` | leitura do código |
| 2 | CRITICAL | O número completo do cartão e a chave do gateway são gravados no log a cada checkout | `src/AppManager.js:45` | o log do servidor mostrou `Processando cartão 4111… na chave pk_live_…` |
| 3 | CRITICAL | God class: `AppManager` cria o schema, popula o banco, registra as rotas, valida a entrada, processa o pagamento e monta o relatório | `src/AppManager.js:4-139` | leitura do código |
| 4 | HIGH | Rotas administrativas sem autenticação: relatório financeiro e exclusão de usuário | `src/AppManager.js:80`, `131` | as duas responderam 200 sem nenhuma credencial |
| 5 | MEDIUM | Excluir um usuário deixa matrículas e pagamentos órfãos; o erro é ignorado e a resposta é de sucesso mesmo para id inexistente | `src/AppManager.js:131-137` | depois do `DELETE /api/users/1`, o relatório passou a mostrar o aluno como "Unknown" |
| 6 | MEDIUM | N+1 no relatório financeiro (uma query por matrícula para o aluno e outra para o pagamento), com erros ignorados | `src/AppManager.js:89-127` (o `err` é ignorado em `92`, `104` e `106`) | a ordem de cursos e alunos mudou entre três chamadas seguidas |
| 7 | LOW | Nomes crípticos nas variáveis e no contrato da API: `u`, `e`, `p`, `cid`, `cc` e os campos `usr`, `eml`, `pwd`, `c_id` | `src/AppManager.js:29-33` | leitura do código |
| 8 | LOW | `console.log` no lugar de log estruturado | `src/AppManager.js:45`, `src/utils.js:13`, `src/app.js:13` | as mensagens apareceram no console do servidor |

Por que cada um importa:

1. Quem tem acesso ao repositório tem acesso ao gateway de pagamento e ao banco. O segredo precisa sair do código e ser trocado.
2. Gravar número de cartão em log viola as regras de PCI e espalha dado sensível e credencial por qualquer sistema que colete logs.
3. Sem camadas, nada se testa isoladamente, e qualquer mudança no pagamento ou no relatório mexe na mesma classe que cria o banco.
4. Qualquer pessoa vê a receita e os alunos de cada curso, e apaga usuários.
5. A integridade dos dados quebra, e a própria mensagem de resposta admite isso ("as matrículas e pagamentos ficaram sujos no banco").
6. O custo cresce com o número de matrículas. Como os erros são ignorados, uma falha de banco derruba o processo (`enrollments.length` de `undefined`), e a ordem de saída muda a cada chamada.
7. O contrato da API fica obscuro para quem a consome, e o código fica difícil de ler.
8. Não há nível nem formato, e o console recebe dado sensível (item 2).

### Projeto 3: `task-manager-api` (Python/Flask)

Resumo: CRITICAL 2 · HIGH 2 · MEDIUM 2 · LOW 2

| # | Severidade | Problema | Onde | Evidência |
|---|---|---|---|---|
| 1 | CRITICAL | O hash da senha é devolvido pela API: o `to_dict` do usuário inclui `password` e é usado em `/users/<id>`, `POST /users`, `PUT /users/<id>` e no login | `models/user.py:21` | o `POST /login` devolveu `"password": "81dc9bdb…"` |
| 2 | CRITICAL | Senha guardada com MD5, sem salt | `models/user.py:27-32` | o hash devolvido é o MD5 de `1234`, a senha do seed |
| 3 | HIGH | Não existe autenticação nem autorização: o login devolve um token falso (`fake-jwt-token-<id>`) e qualquer pessoa cria um usuário `admin` | `routes/user_routes.py:52`, `71`, `210` | `POST /users` com `"role": "admin"`, sem credencial, devolveu 201 |
| 4 | HIGH | Regra de negócio nas rotas, com a camada de serviço ignorada: a regra de tarefa atrasada está copiada 6 vezes, embora `Task.is_overdue()` exista e nunca seja chamada | `routes/task_routes.py:30-39`, `71-80`, `284-287`; `routes/user_routes.py:171-180`; `routes/report_routes.py:34-37`, `132-135`; `models/task.py:50-60` | leitura do código |
| 5 | MEDIUM | Queries N+1: usuário e categoria buscados um a um para cada task; os relatórios consultam usuário por usuário e categoria por categoria | `routes/task_routes.py:41-57`, `routes/user_routes.py:22`, `routes/report_routes.py:55-68`, `160-164` | leitura do código |
| 6 | MEDIUM | APIs obsoletas: `Query.get()` (legado no SQLAlchemy 2.x; substituto `db.session.get()`) e `datetime.utcnow()` (obsoleto no Python 3.12; substituto `datetime.now(timezone.utc)`) | `Query.get`: `routes/task_routes.py:42`, `51`, `67`, `117`, `122`, `158`, `188`, `195`, `227`; `routes/user_routes.py:29`, `94`, `136`, `155`; `routes/report_routes.py:105`, `192`, `213`. `utcnow`: `models/task.py:15-16`, `52`; `models/user.py:14`; `models/category.py:11`; `routes/task_routes.py:31`, `72`, `215`, `285`; `routes/user_routes.py:172`; `routes/report_routes.py:35`, `42`, `45`, `71`, `133`; `seed.py:66-74` | rodando com `python -W default`, a aplicação emitiu `LegacyAPIWarning` e `DeprecationWarning` nessas linhas |
| 7 | LOW | Imports sem uso: `os`, `sys` e `json` em `app.py`; `json`, `os`, `sys` e `time` em `routes/task_routes.py`; `hashlib` e `json` em `routes/user_routes.py`; `json`, `format_date` e `calculate_percentage` em `routes/report_routes.py`; `json` em `models/task.py`; `os`, `json`, `sys`, `math` e `hashlib` em `utils/helpers.py` | `app.py:7`, `routes/task_routes.py:7`, `routes/user_routes.py:6`, `routes/report_routes.py:7-8`, `models/task.py:3`, `utils/helpers.py:3-7` | busca pelos usos no projeto |
| 8 | LOW | Código morto: `NotificationService` nunca é usado; nada de `utils/helpers.py` é chamado; `validate_status`, `validate_priority`, `is_overdue` e `is_admin` nunca são chamados; `marshmallow`, `requests` e `python-dotenv` estão no `requirements.txt` sem uso | `services/notification_service.py`, `utils/helpers.py`, `models/task.py:38-60`, `models/user.py:34-38`, `requirements.txt:4-6` | busca pelos usos no projeto |

Por que cada um importa:

1. Qualquer leitura de usuário entrega o hash da senha. Com MD5 (item 2), isso equivale a entregar a senha.
2. MD5 sem salt se quebra por tabela pronta em segundos. Senha exige um algoritmo lento e com salt.
3. Com o token falso, nenhuma rota é protegida. Como o perfil é escolhido por quem se cadastra, qualquer pessoa vira administrador.
4. As pastas `models/`, `routes/`, `services/` e `utils/` passam a impressão de uma arquitetura em camadas, mas a regra de negócio está nas rotas. Mudar o critério de atraso exige editar seis lugares.
5. O número de queries cresce com o volume de tasks e de usuários, e as listagens e os relatórios ficam mais lentos.
6. As duas APIs serão removidas em versões futuras do SQLAlchemy e do Python. Quando isso acontecer, a aplicação quebra numa atualização de dependência.
7. Imports sem uso são ruído e sugerem dependências que não existem.
8. O código morto engana quem lê: parece haver notificação por e-mail e validação centralizada, e não há. Três dependências são instaladas sem uso.

## Construção da Skill

A skill está em `.claude/skills/refactor-arch/`, com uma cópia idêntica em cada um dos três projetos. São um `SKILL.md` e seis arquivos de referência, com 2.065 linhas no total.

### Estrutura do `SKILL.md` e das referências

O `SKILL.md` tem 145 linhas e três partes:

1. **Metadados.** `disable-model-invocation: true` faz a skill rodar só quando chamada com `/refactor-arch`, nunca por iniciativa do modelo. `allowed-tools` libera sem pergunta apenas ferramentas de leitura, que são o que as Fases 1 e 2 usam.
2. **Regras invioláveis, no topo.** Nenhum arquivo do projeto muda antes do `y`, nem o relatório: ele é impresso na Fase 2 e gravado só depois da resposta. Todo finding tem arquivo e linha conferidos. O contrato da API é preservado, e toda mudança de comportamento cita o finding que a justifica. O comando de execução original continua funcionando. O código original e os dados locais vão para backup. A aplicação sobe só em `127.0.0.1`. Nenhum processo que a skill não iniciou é encerrado. Nenhuma dependência nova é adicionada. Nenhuma verificação é marcada como feita sem ter sido executada.
3. **As três fases, em passos numerados**, com uma tabela que diz qual referência ler e em que momento. As referências entram no contexto só quando a fase precisa delas, e não todas de uma vez.

| Referência | Linhas | Lida em | Conteúdo |
|---|---|---|---|
| `project-analysis.md` | 142 | Fase 1 | detecção de linguagem, framework, banco, domínio e arquitetura; quais arquivos contar; formato do bloco `PHASE 1` |
| `anti-patterns-catalog.md` | 288 | Fase 2 | 24 anti-patterns com severidade, sinais de detecção em Python e JavaScript e a transformação que os corrige |
| `audit-report-template.md` | 88 | Fase 2 | formato do relatório, ordenação, regras de linha e numeração automática em `reports/`, sem sobrescrever relatório anterior |
| `mvc-guidelines.md` | 156 | Fase 3 | camadas, regra de dependência, estrutura-alvo por stack, configuração, erros e o caso de projeto com camadas parciais |
| `refactoring-playbook.md` | 882 | Fase 3 | transformações T01 a T16, todas com código de antes e depois em Python e JavaScript |
| `validation.md` | 364 | Fase 3 | pasta de trabalho, inventário de rotas, plano de requisições, bancos descartáveis, script de rodada, comparação, reauditoria e resumo final |

O playbook usa um domínio neutro (eventos, reservas e clientes), diferente dos três projetos. Assim a skill aprende a transformação, e não a solução de um projeto específico. Uma busca no texto da skill confirmou que nenhum nome de tabela, rota ou classe dos projetos aparece na skill.

### Catálogo de anti-patterns

São 24 anti-patterns: 6 CRITICAL, 6 HIGH, 8 MEDIUM e 4 LOW. Cada um tem um ID estável (`AP-01` a `AP-24`), o nome usado no relatório, sinais de detecção conceituais com exemplos nas duas linguagens e a transformação do playbook que o corrige.

| Grupo | Anti-patterns | Por que entrou |
|---|---|---|
| Segurança | AP-01 SQL Injection, AP-02 credenciais no código, AP-03 dado sensível exposto, AP-04 senha mal armazenada, AP-05 rota administrativa sem autenticação, AP-10 configuração insegura fixa, AP-11 autorização ausente ou falsa | Foram os problemas mais graves da análise manual. Todos foram confirmados com requisição: login por injeção, hash de senha devolvido pela API, rotas que apagam dados abertas a qualquer um. |
| Arquitetura (MVC e SOLID) | AP-06 God class, AP-07 regra de negócio na camada errada, AP-08 estado global mutável, AP-12 acoplamento sem injeção de dependência, AP-16 código duplicado | São o alvo da Fase 3: os três projetos misturam HTTP, regra e SQL, mesmo o que já tem pastas de camada. |
| Integridade de dados | AP-09 operação sem transação, AP-14 entrada sem validação, AP-18 estado inconsistente ou falso sucesso | Corrompem dados sem erro visível: estoque negativo, pedido sem pagamento, exclusão que responde sucesso sem ter apagado nada. |
| Contrato e erros | AP-15 tratamento de erro espalhado ou engolido, AP-19 formato de resposta inconsistente | Os três respondiam erros em texto, HTML e JSON, conforme a rota. |
| Desempenho | AP-13 N+1 | Aparece nos relatórios e listagens dos três projetos. |
| APIs obsoletas | AP-17 | Exigência do desafio. Traz uma tabela de APIs obsoletas por stack (Python 3.12, SQLAlchemy 2, Flask, Node.js e Express), com o equivalente moderno, e também a busca por pacotes marcados como obsoletos no lockfile. |
| Legibilidade | AP-20 callbacks aninhados, AP-21 `print`/`console.log` como log, AP-22 números mágicos, AP-23 código morto, AP-24 nomes ruins | Problemas de baixo risco, mas presentes em todos os projetos. AP-20 cobre o estilo de callbacks do Node.js. |

A severidade padrão pode subir ou descer um nível, e o relatório precisa justificar a mudança. Por exemplo, a validação ausente de quantidade no projeto 1 subiu para HIGH porque permite fraude.

### Como a skill é agnóstica de tecnologia

- **Sinais conceituais.** O catálogo descreve o conceito ("consulta montada por concatenação", "segredo literal", "log pela saída padrão") e dá exemplos em Python e JavaScript como ilustração. Para outra linguagem, a skill procura a construção equivalente.
- **Estrutura-alvo derivada da stack.** As guidelines definem as mesmas camadas para qualquer stack, com o nome idiomático de cada uma: `views/` com Blueprints no Flask e `routes/` com `express.Router()` no Express.
- **Projeto monolítico e projeto com camadas parciais.** No monolítico, as camadas são criadas do zero. No parcial, as pastas que já existem ficam onde estão e só as que faltam são criadas. Foi o que aconteceu no projeto 3, que manteve `models/` e `routes/`.
- **Validação caixa-preta por HTTP.** A Fase 3 valida pelo comportamento externo: um script em bash com `curl` chama cada rota antes e depois e compara status e corpo. Isso funciona igual para Flask e Express, sem depender de testes que os projetos não têm.
- **Execução segura em qualquer stack.** O original sobe só em `127.0.0.1` sem que o código dele seja editado: no Flask, pela linha de comando `flask run --host 127.0.0.1`; no Node.js, por um módulo carregado com `node -r` que força o host do `listen`. Se o servidor escutar em outro endereço, a rodada aborta.

### Validação embutida na Fase 3

Antes de editar qualquer arquivo, a skill:

1. copia o código original para uma pasta de trabalho fora do projeto;
2. monta o inventário de rotas e um plano de requisições com casos de sucesso e de erro;
3. tira de cena os bancos locais e força bancos descartáveis (arquivo novo na pasta de trabalho ou em memória) no seed e nas rodadas. Se não consegue comprovar que o banco efetivo é descartável, não grava nada;
4. roda o plano contra o original, com os avisos de API obsoleta ligados (`python -W default`, `node --trace-deprecation`).

Depois de refatorar, roda o mesmo plano, compara as respostas e exige que toda diferença esteja na lista de mudanças intencionais. Também confere que as rotas administrativas respondem 401 sem token, refaz a auditoria estática e devolve os dados que tirou de cena. No fim de cada rodada, encerra só o processo que ela mesma iniciou.

### Desafios encontrados e como foram resolvidos

- **Exemplos que entregavam a resposta.** Os primeiros exemplos do playbook usavam nomes dos próprios projetos. Foram reescritos num domínio neutro, e uma busca confirma que não sobrou nenhum nome dos projetos na skill.
- **Erros no próprio playbook.** Uma revisão independente da skill achou 16 problemas antes da primeira execução, e uma segunda revisão achou mais um, no script de rodada. Alguns exemplos:
  - a transformação de injeção de dependência perdia a criação do schema e do seed;
  - um teste de chave em `sqlite3.Row` olhava os valores, e não as chaves;
  - as transações no Express dividiam uma única conexão entre requisições simultâneas, o que foi resolvido com uma fila de transações. A revisão independente da entrega mostrou que leituras e gravações avulsas também precisavam passar pela fila (ver Resultados);
  - a Fase 2 rodava a aplicação para achar avisos de API obsoleta, o que contrariava a regra de não executar nada antes do `y`. Essa conferência passou para a rodada "antes" da Fase 3.
- **Shell do Windows.** No Claude Code para Windows, variáveis do bash não sobrevivem entre comandos, e o plano de requisições pode vir com fim de linha CRLF ou sem quebra na última linha. Por isso a rodada virou um script único (`rodada.sh`), que trata os dois casos e recebe a pasta de trabalho por parâmetro.
- **Rede.** Os originais escutam em `0.0.0.0`, e os Flask ainda sobem com o depurador ligado. A regra de subir só em `127.0.0.1` foi escrita primeiro para o Flask. Antes do projeto 2, foi estendida ao Node.js com o módulo `localhost-only.js` (commit `47e9a69`).
- **Porta ocupada.** Na preparação do projeto 2, a porta 3000 estava ocupada por outro programa. A skill foi escrita para parar e avisar nesse caso, nunca para encerrar o processo de outro programa.
- **Decisão de produto.** No projeto 2, a skill corrigiu os registros órfãos fazendo a exclusão de usuário apagar também matrículas e pagamentos. Ela mesma pediu confirmação disso antes do commit, porque a receita do relatório cai. A decisão foi trocar por anonimização, num commit manual e separado (ver Resultados).
- **Desvios observados nas execuções.** Na execução do projeto 3, a skill não imprimiu o bloco `PHASE 1` e foi direto ao relatório. Uma reexecução das Fases 1 e 2, em 22/12/2026, imprimiu o bloco (ver Resultados). Nas três execuções, o boot foi validado só no fim da refatoração, e não depois de cada grupo de transformações, como o `SKILL.md` pedia. A validação final passou nos três, mas os desvios ficam registrados no checklist. A skill corrigida trocou essa instrução por um teste de boot obrigatório antes da rodada "depois" (`b2861ee`) e passou a abrir a resposta final da Fase 2 com o bloco `PHASE 1` (`b0d312a`). Ver "Quarta revisão".

## Resultados

A skill foi executada uma vez em cada projeto, em 21/12/2026, com o Claude Code. Cada resultado está num commit próprio:

| Projeto | Commit do resultado |
|---|---|
| `code-smells-project` | `6eba9b6`, mais o ajuste manual `86f2832` |
| `ecommerce-api-legacy` | `f412bda`, mais os ajustes manuais `1606ad8` e `7dcbe28` |
| `task-manager-api` | `e309896`, mais os ajustes manuais `4334f53`, `283eeb7`, `839af9c` e `86f2832` |

Nenhum resultado foi editado à mão, com exceção do ajuste `1606ad8`, explicado em Mudanças de comportamento, e dos ajustes que vieram das revisões independentes descritas no fim desta seção: `7dcbe28` no projeto 2; `4334f53`, `283eeb7` e `839af9c` no projeto 3; e `86f2832` nos projetos 1 e 3.

### Resumo das auditorias

| Projeto | Stack | Arquivos analisados | CRITICAL | HIGH | MEDIUM | LOW | Total | Relatório |
|---|---|---|---|---|---|---|---|---|
| `code-smells-project` | Python + Flask 3.1.1 | 4 (~780 linhas) | 8 | 7 | 6 | 4 | 25 | [`audit-project-1.md`](reports/audit-project-1.md) |
| `ecommerce-api-legacy` | Node.js + Express 4.22.1 | 3 (~180 linhas) | 5 | 6 | 7 | 4 | 22 | [`audit-project-2.md`](reports/audit-project-2.md) |
| `task-manager-api` | Python + Flask 3.0.0 | 15 (~1.158 linhas) | 4 | 3 | 8 | 4 | 19 | [`audit-project-3.md`](reports/audit-project-3.md) |

Os 24 itens da Análise Manual aparecem nos três relatórios, 8 por projeto. As referências de arquivo e linha foram conferidas no código original. As 254 do projeto 1 e as 228 do projeto 3 foram checadas por script, que confirmou que cada linha citada existe no arquivo. As do projeto 2 foram lidas uma a uma contra o código.

APIs obsoletas encontradas:

- **projeto 1:** nenhuma, nem na leitura do código nem na execução com avisos ligados;
- **projeto 2:** 9 pacotes transitivos marcados como obsoletos no `package-lock.json`, todos trazidos pelo `sqlite3`;
- **projeto 3:** `datetime.utcnow()` e `Query.get()`, confirmados também pelos avisos em execução.

### Estrutura antes e depois

**`code-smells-project`**: monolítico, virou camadas em `src/`.

```
Antes                     Depois
app.py                    app.py                  ponto de entrada fino
controllers.py            .env.example
models.py                 src/
database.py               ├── app.py              create_app(): composition root
                          ├── errors.py, security.py
                          ├── config/             settings.py, constants.py
                          ├── models/             database, produto, usuario, pedido, sistema
                          ├── controllers/        produto, usuario, pedido, relatorio, sistema, validation
                          ├── views/              Blueprints: produto, usuario, pedido, relatorio, sistema
                          ├── middlewares/        admin_auth.py, error_handler.py
                          └── services/           notificacao_service.py
```

**`ecommerce-api-legacy`**: a God class `AppManager` virou camadas em `src/`.

```
Antes                     Depois
src/app.js                src/app.js              ponto de entrada: compõe e chama o listen
src/AppManager.js         src/container.js        composition root
src/utils.js              src/errors.js
                          src/config/             index.js, logger.js
                          src/models/             database, user, course, enrollment, payment, auditLog, password, paymentStatus
                          src/controllers/        checkout, checkout.validation, report, user
                          src/routes/             checkout, report, user (express.Router)
                          src/middlewares/        adminAuth, asyncHandler, errorHandler
                          src/services/           paymentGateway (simulado, como no original)
```

**`task-manager-api`**: as camadas parciais foram mantidas, e as que faltavam foram criadas ao lado delas.

```
Antes                     Depois
app.py                    app.py                  entrada e create_app()
database.py               database.py             sessão, commit com rollback
seed.py                   seed.py                 transação única
models/                   models/                 task, user, category (regras de domínio e consultas)
routes/                   routes/                 task, user, category, report (só HTTP)
services/                 controllers/            task, user, category, report, validation, metrics
utils/                    config/                 settings.py, constants.py
                          middlewares/            error_handler.py, admin_auth.py
                          errors.py, .env.example
```

`services/` e `utils/` foram removidos: nada do que tinham era chamado pela aplicação.

### Validação

Duas validações independentes, com números diferentes porque usam planos diferentes:

| Projeto | Rodada da própria skill (antes × depois) | 401 sem token | Baseline independente (antes × depois) |
|---|---|---|---|
| `code-smells-project` | 76 de 76 chamadas iguais ou com mudança intencional | 8 de 8 | 42 de 47 respostas idênticas; as 5 diferentes são intencionais |
| `ecommerce-api-legacy` | 18 de 18 | 5 de 5 | 10 de 10 com o mesmo status; os corpos que mudaram são intencionais |
| `task-manager-api` | 97 de 97 | 7 de 7 | 48 de 54 idênticas, desconsiderando datas; as 6 diferentes são intencionais |

- **Rodada da skill.** É o plano que a skill monta na Fase 3.
- **Baseline independente.** É uma sequência fixa de requisições, gravada contra o código original antes de a skill existir e repetida contra o refatorado, sempre em `127.0.0.1`.

Além das baselines, foram feitas sondas contra o código refatorado:

- **Projeto 1:** a injeção no login responde 401, a quantidade negativa responde 400 sem mexer no estoque, e o pedido inexistente responde 404.
- **Projeto 2:**
  - cartão ou senha enviados como número respondem 400; no original, derrubavam o processo;
  - 10 checkouts simultâneos com o mesmo e-mail criam um único usuário;
  - uma falha no meio do checkout desfaz a transação inteira.
- **Projeto 3:**
  - um anônimo não cria administrador, não promove conta e não troca a senha de ninguém (401);
  - uma senha antiga em MD5 entra e é regravada com hash forte no login.

Depois da refatoração, a execução com avisos ligados não mostrou nenhum aviso de API obsoleta nos três projetos.

### Mudanças de comportamento

Toda diferença de resposta está ligada a um finding e foi listada pela skill em "Behavior changes". As principais:

- **Nos três projetos:**
  - rotas administrativas exigem `Authorization: Bearer <ADMIN_TOKEN>` e respondem 401 sem ele;
  - senhas e segredos saíram das respostas e dos logs;
  - entradas inválidas respondem 400, e não 500;
  - todos os erros saem em JSON;
  - a aplicação sobe em `127.0.0.1` com debug desligado.
- **`code-smells-project`:** cancelar um pedido devolve o estoque, alterar um pedido inexistente responde 404 e excluir um produto já vendido responde 409. Depois do ajuste `86f2832`, texto que não cabe em UTF-8 (um surrogate isolado, como `\ud800`) responde 400 no cadastro de produto e de usuário e no login; o original respondia 500.
- **`ecommerce-api-legacy`:** o checkout é uma transação única, e um cartão recusado não grava mais o usuário. O relatório financeiro tem ordem fixa e é montado com uma única consulta.
- **`task-manager-api`:** só um administrador atribui o papel `admin` ou `manager` e troca senha, papel ou situação de um usuário. O CORS fica desligado até `CORS_ORIGINS` ser definido. Depois do ajuste `4334f53`, `user_id` e `category_id` que não são inteiro positivo (fração, booleano, zero, negativo, texto) respondem 400 sem gravar. O original respondia 404 para fração e texto, aceitava `true` como o id 1 e gravava 0 para `0` e `false`. Depois do ajuste `283eeb7`, texto vazio também responde 400 (o original o gravava no campo), e só `null` desfaz o vínculo. Id acima do maior inteiro do SQLite responde 400 no corpo e nos filtros da busca, e 404 no caminho da URL; no original, os dois casos davam 500. Depois do ajuste `839af9c`, id em texto com mais de 4.300 dígitos também responde 400. Depois do ajuste `86f2832`: e-mail repetido em cadastros ou alterações simultâneos responde 409, onde o original e a refatoração da skill davam 500 para parte das requisições; texto que não cabe em UTF-8 responde 400 em título, descrição, tags, nome, senha, categoria e login, onde o original dava 500; e e-mail terminado em quebra de linha responde 400, que o original gravava.

**Ajuste manual no projeto 2 (`1606ad8`).** A skill corrigiu os registros órfãos fazendo a exclusão de usuário apagar também as matrículas e os pagamentos, e pediu confirmação disso. Apagar pagamento altera o histórico financeiro: na baseline, a receita do relatório caiu de 1.991 para 497. A exclusão passou a anonimizar o usuário, limpando nome, e-mail e senha e mantendo matrículas e pagamentos. Com isso, o relatório depois da exclusão voltou a ser idêntico ao do original, com o aluno como "Unknown" e a receita intacta, mas sem dado pessoal retido.

### Checklist de validação

| Item | `code-smells-project` | `ecommerce-api-legacy` | `task-manager-api` |
|---|---|---|---|
| **Fase 1** | | | |
| Linguagem detectada corretamente | ✓ Python | ✓ JavaScript (Node.js) | ✓ Python (cabeçalho do relatório) |
| Framework detectado corretamente | ✓ Flask 3.1.1 | ✓ Express 4.22.1 | ✓ Flask 3.0.0 (cabeçalho do relatório) |
| Domínio da aplicação descrito corretamente | ✓ e-commerce | ✓ LMS com checkout | ✓ gerenciamento de tarefas ² |
| Número de arquivos analisados condiz com a realidade | ✓ 4 | ✓ 3 | ✓ 15 |
| **Fase 2** | | | |
| Relatório segue o template | ✓ | ✓ | ✓ |
| Cada finding tem arquivo e linhas exatos | ✓ | ✓ | ✓ |
| Findings ordenados por severidade | ✓ | ✓ | ✓ |
| Mínimo de 5 findings | ✓ 25 | ✓ 22 | ✓ 19 |
| Detecção de APIs obsoletas | ✓ nenhuma encontrada | ✓ lockfile | ✓ `utcnow`, `Query.get` |
| Pausa e pede confirmação antes da Fase 3 | ✓ ¹ | ✓ ¹ | ✓ ¹ |
| **Fase 3** | | | |
| Estrutura de diretórios segue MVC | ✓ | ✓ | ✓ |
| Configuração extraída para módulo de config | ✓ | ✓ | ✓ |
| Models abstraem os dados | ✓ | ✓ | ✓ |
| Views/Routes separadas | ✓ `views/` | ✓ `routes/` | ✓ `routes/` |
| Controllers concentram o fluxo | ✓ | ✓ | ✓ |
| Error handling centralizado | ✓ | ✓ | ✓ |
| Entry point claro | ✓ `app.py` | ✓ `src/app.js` | ✓ `app.py` |
| Aplicação inicia sem erros | ✓ | ✓ | ✓ |
| Endpoints originais respondem corretamente | ✓ | ✓ | ✓ |

¹ Nas três execuções a skill pausou antes de refatorar, mas gravou o relatório em `reports/` antes da pergunta, como a versão da época mandava. A versão atual só grava depois do `y` (commit `ee5c41b`; ver Revisão independente).

² Na execução de 21/12/2026, o bloco `PHASE 1` não foi impresso. O domínio foi confirmado numa reexecução das Fases 1 e 2 em 22/12/2026, descrita em "Reexecução das Fases 1 e 2 no projeto 3".

### Aplicações rodando depois da refatoração

Trechos dos logs da subida de cada projeto com o comando de execução, seguida de algumas requisições. Linhas repetitivas foram omitidas, como os avisos do servidor de desenvolvimento.

Nenhuma variável de host foi definida: o `127.0.0.1` é o padrão do código refatorado. Nos projetos 1 e 3, o banco foi apontado para uma pasta fora do repositório (`DATABASE_PATH` e `DATABASE_URL`). Os logs do Flask usam o horário local (UTC−3), e o do Node.js usa UTC.

**`code-smells-project`**: `ADMIN_TOKEN=... python app.py`

```
2026-12-21 21:44:35,497 WARNING src.config.settings SECRET_KEY não definida; usando chave aleatória desta execução
 * Serving Flask app 'src.app'
 * Debug mode: off
 * Running on http://127.0.0.1:5000
2026-12-21 21:44:36,092 INFO werkzeug 127.0.0.1 - - [21/Dec/2026 21:44:36] "GET / HTTP/1.1" 200 -
2026-12-21 21:44:36,150 INFO werkzeug 127.0.0.1 - - [21/Dec/2026 21:44:36] "GET /produtos HTTP/1.1" 200 -
2026-12-21 21:44:36,216 INFO werkzeug 127.0.0.1 - - [21/Dec/2026 21:44:36] "GET /relatorios/vendas HTTP/1.1" 401 -
2026-12-21 21:44:36,278 INFO werkzeug 127.0.0.1 - - [21/Dec/2026 21:44:36] "GET /relatorios/vendas HTTP/1.1" 200 -
```

O mesmo `GET /relatorios/vendas` respondeu 401 sem o token e 200 com ele.

**`ecommerce-api-legacy`**: `ADMIN_TOKEN=... PORT=3001 npm start`

A porta 3001 foi usada porque a 3000 estava ocupada por outro programa na máquina.

```
> desafio-arquitetura-ia-boilerplate@1.0.0 start
> node src/app.js

{"ts":"2026-12-22T00:47:32.085Z","level":"info","msg":"server.started","host":"127.0.0.1","port":3001}
{"ts":"2026-12-22T00:47:33.782Z","level":"info","msg":"payment.authorized","cardLast4":"1111","status":"PAID"}
```

As respostas foram:

- `POST /api/checkout`: `{"msg":"Sucesso","enrollment_id":2}`;
- `GET /api/admin/financial-report` sem token: 401;
- o mesmo relatório com token: `[{"course":"Clean Architecture","revenue":1994,...},{"course":"Docker","revenue":0,"students":[]}]`.

**`task-manager-api`**: `python seed.py` e depois `ADMIN_TOKEN=... python app.py`

```
Seed concluído com sucesso!
  3 usuários
  4 categorias
  10 tasks

 * Serving Flask app 'app'
 * Debug mode: off
 * Running on http://127.0.0.1:5000
2026-12-21 21:47:47,175 INFO werkzeug 127.0.0.1 - - [21/Dec/2026 21:47:47] "GET / HTTP/1.1" 200 -
2026-12-21 21:47:47,256 INFO werkzeug 127.0.0.1 - - [21/Dec/2026 21:47:47] "GET /tasks HTTP/1.1" 200 -
2026-12-21 21:47:47,314 INFO werkzeug 127.0.0.1 - - [21/Dec/2026 21:47:47] "GET /reports/summary HTTP/1.1" 200 -
2026-12-21 21:47:47,375 INFO werkzeug 127.0.0.1 - - [21/Dec/2026 21:47:47] "DELETE /users/3 HTTP/1.1" 401 -
2026-12-21 21:47:47,454 INFO controllers.user_controller Usuário deletado: id=3
2026-12-21 21:47:47,454 INFO werkzeug 127.0.0.1 - - [21/Dec/2026 21:47:47] "DELETE /users/3 HTTP/1.1" 200 -
```

### Comportamento da skill em stacks diferentes

- **Flask monolítico (projeto 1).** A skill criou as camadas do zero em `src/`, com Blueprints em `views/`, e manteve `app.py` como ponto de entrada. Com SQL manual sobre `sqlite3`, ela trocou a conexão global por uma conexão por requisição e protegeu a baixa de estoque com transação e `UPDATE` condicional.
- **Express com callbacks (projeto 2).** A estrutura foi a do Express: `routes/` com `express.Router()` e um `container.js` como composition root. A skill encapsulou o `sqlite3` em Promises, reescreveu os fluxos com `async/await` e criou uma fila de transações, porque o banco em memória tem uma única conexão. Nas APIs obsoletas, olhou o lockfile, já que o código não usava nenhuma.
- **Flask com camadas parciais (projeto 3).** A skill não moveu nada para `src/`: manteve `models/` e `routes/`, criou `controllers/`, `config/` e `middlewares/` ao lado delas e usou os métodos que já existiam e nunca eram chamados, como `is_overdue()`. Com SQLAlchemy, aplicou `joinedload` e `GROUP BY` e trocou as APIs obsoletas do SQLAlchemy 2.
- **O que se manteve igual nas três stacks:**
  - a mesma escala de severidade e o mesmo formato de relatório;
  - o mesmo critério para mudar comportamento: só quando corrige um finding;
  - a mesma validação por HTTP;
  - autenticação completa ficou como pendência nos três, por ser decisão de produto.

### Pendências registradas pela skill

| Projeto | Pendências |
|---|---|
| `code-smells-project` | falta autenticação por usuário; `/admin/query` ainda executa SQL livre para quem tem o token, e removê-la é decisão de produto; as notificações continuam simuladas |
| `ecommerce-api-legacy` | o checkout com e-mail já cadastrado não confere a senha; os 9 pacotes obsoletos continuam, porque atualizar o `sqlite3` é troca de versão major |
| `task-manager-api` | o login ainda devolve um token que nenhuma rota confere; importar `app.py` ainda cria as tabelas |
| Todos | os segredos antigos continuam no histórico do git e precisam ser trocados |

### Revisão independente

Depois do commit `92322f6`, uma revisão independente leu a skill e, segundo o parecer, rodou de novo as três APIs, com 51 chamadas ao original e 69 ao refatorado. Os achados abaixo foram confirmados aqui antes da correção. Os dois de código foram reproduzidos com banco em memória, sem subir servidor; os três da skill foram conferidos no texto dela.

| Achado | Onde | Correção | Commit |
|---|---|---|---|
| Uma leitura ou gravação avulsa caía dentro da transação aberta de um checkout. O relatório via uma venda ainda não confirmada, e o `ROLLBACK` de um checkout com falha desfazia uma anonimização já respondida com 200. | projeto 2 | Todo acesso ao banco passa pela fila da conexão única. Dentro da transação, o acesso é direto. | `7dcbe28` |
| `user_id: 1.5` vinculava a task ao usuário 1, com 201; o original respondia 404. O mesmo valia para `category_id: 2.7`. | projeto 3 | Só inteiro positivo, como número ou texto de dígitos. O resto responde 400 sem gravar; inteiro inexistente continua 404. Para `true`, `0` e `false`, que o original aceitava, o 400 é mudança intencional (validação de entrada, AP-14). | `4334f53` |
| A skill gravava o relatório antes da pergunta e podia sobrescrever um relatório anterior do mesmo projeto. | skill | O relatório é gravado só depois do `y`, sempre com número novo. | `ee5c41b` |
| A validação isolava só os bancos dentro da pasta do projeto. Um `DATABASE_URL` no ambiente ou no `.env` poderia receber o seed. | skill | Seed e rodadas usam banco descartável por variável. Sem isolamento comprovado, nada é gravado. | `ee5c41b` |
| No fim da rodada, o script encerrava quem estivesse escutando na porta. | skill | O script guarda a referência do processo iniciado. Se a porta estiver com outro processo, aborta ou avisa, sem encerrar nada. | `ee5c41b` e `bb81afc` |

- **Testes depois das correções.**
  - **Baselines independentes repetidas na versão atual:** no projeto 2, 10 de 10 respostas iguais às de antes dos ajustes; no projeto 3, 54 de 54 iguais, desconsiderando os campos gerados pelo relógio (`created_at`, `updated_at`, `generated_at` e a `due_date` que o seed calcula a partir da data atual).
  - **Projeto 2:** o rollback de um checkout não desfaz mais a anonimização, e a leitura feita durante a transação não vê a venda provisória. Dez checkouts simultâneos com o mesmo e-mail criam um usuário.
  - **Projeto 3:** fração, booleano, zero, negativo e texto respondem 400, e nada é gravado.
  - **Script de rodada revisado:** foi executado contra um servidor descartável em `127.0.0.1`. Encerrou o próprio processo e liberou a porta, e uma falha de boot foi detectada na hora.
- **Limite.** As três execuções completas que geraram o código publicado foram feitas em 21/12/2026, com a versão da skill daquela data. Depois desta revisão, a skill corrigida rodou só as Fases 1 e 2 do projeto 3 (ver "Reexecução das Fases 1 e 2 no projeto 3"). As execuções completas posteriores, sempre em cópias descartáveis, estão em "Quarta revisão".
- **Também apontado:** a falta do bloco `PHASE 1` na execução do projeto 3. Resolvido pela reexecução descrita em "Reexecução das Fases 1 e 2 no projeto 3".
- **Pontos herdados que ficaram como estavam.** No projeto 1, `preco_max=0` é ignorado na busca, e o resumo de vendas soma pedidos cancelados. Os dois comportamentos já existiam no original.

### Revalidação

Uma segunda revisão independente conferiu o commit `621dbac`. Ela confirmou as correções da tabela acima e apontou mais cinco pontos. Quatro foram corrigidos. O quinto, a evidência da Fase 1 do projeto 3, foi resolvido pela reexecução descrita a seguir.

| Apontamento | Onde | Correção | Commit |
|---|---|---|---|
| O script só verificava se o processo iniciado continuava vivo. Um processo alheio que ocupasse a porta durante o boot seria usado e encerrado. | skill | Antes da primeira requisição, o script confere pela cadeia de processos pais que quem escuta é o processo iniciado ou um filho dele. No Git Bash, usa o PID do Windows. Se não for, aborta sem usar a porta, e só encerra a árvore do processo que iniciou. | `8c2fb0f` |
| Id acima de 9.223.372.036.854.775.807 dava 500 por estouro na consulta ao SQLite. | projeto 3 | 400 no corpo e nos filtros da busca, 404 no caminho da URL. O caso do filtro e o do caminho não estavam no parecer e foram achados na conferência. | `283eeb7` |
| Texto vazio em `user_id` ou `category_id` desfazia o vínculo. | projeto 3 | Responde 400; só `null` desfaz o vínculo. | `283eeb7` |
| A classe do exemplo T09 usava `#run` e `#get` sem declará-los, e o Node recusava a sintaxe. | skill | Exemplo completo, com `#run`, `#get` e `#all`. | `8c2fb0f` |

- **Testes.**
  - **Script de rodada**, contra servidores descartáveis em `127.0.0.1`:
    - rodada normal;
    - servidor num processo filho, como o reloader do Flask ou o `npm start`: a árvore inteira foi encerrada;
    - falha de boot, detectada na hora;
    - outro processo ocupando a porta durante o boot: a rodada abortou sem enviar requisição e sem encerrar esse processo.
  - **Exemplo T09:** passa no `node --check`. Executado no cenário de rollback, a gravação avulsa persistiu.
  - **Projeto 3:**
    - baseline independente com 54 de 54 respostas iguais, desconsiderando os campos gerados pelo relógio;
    - número e texto fora da faixa respondem 400 nos dois campos e nos filtros, e 404 no caminho;
    - o maior inteiro válido sem registro responde 404, e `null` continua desfazendo o vínculo.

### Reexecução das Fases 1 e 2 no projeto 3

Para suprir o bloco `PHASE 1` que faltou na execução de 21/12/2026, a skill revisada (commit `29d46b9`) foi executada de novo em 22/12/2026, numa cópia limpa do repositório original (`6d1ce62`). Dessa vez a reexecução foi feita pelo Claude Code, em modo não interativo, com `claude -p "/refactor-arch"` no PowerShell. Nesse modo a execução termina na pergunta da Fase 2 e ninguém responde `y`, o que equivale a responder `n`.

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python (3.12.0 no ambiente local)
Framework:     Flask 3.0.0
Dependencies:  flask-sqlalchemy 3.1.1, flask-cors 4.0.0, marshmallow 3.20.1, requests 2.31.0, python-dotenv 1.0.0
Domain:        API de gerenciamento de tarefas (tasks, usuários, categorias), com login e relatórios de produtividade
Architecture:  Camadas parciais — models/, routes/, services/ e utils/ existem, mas a regra de negócio está nas rotas, e services/ e utils/ não são usados de fato
Source files:  15 files analyzed
DB tables:     tasks, users, categories
Database:      SQLite (sqlite:///tasks.db) via ORM (Flask-SQLAlchemy)
Entry point:   app.py (python app.py, porta 5000, host 0.0.0.0, debug ligado; python seed.py antes do primeiro boot)
================================
```

- **Fase 1:** a stack, o domínio de gerenciamento de tarefas, a arquitetura em camadas parciais e os 15 arquivos foram identificados corretamente.
- **Fase 2:** o relatório saiu com 20 achados (4 CRITICAL, 3 HIGH, 8 MEDIUM, 5 LOW). São os 19 de `audit-project-3.md` mais um LOW: AP-18 no serviço de notificação, que ignora a falha de envio, mas não é usado. O relatório oficial continua sendo o da execução de 21/12/2026.
- **Confirmação antes de gravar:** a execução parou em `Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]`. Depois dela, `git status --short` na cópia mostrou só `?? task-manager-api/.claude/`, a skill copiada. Não foi criada a pasta `reports/` nem alterado nenhum arquivo, o que comprova a correção `ee5c41b` numa execução real.

### Terceira revisão

Uma terceira revisão independente conferiu o commit `9ccbd1c`, recomendou a entrega e confirmou os cinco pontos da revalidação. Restou um apontamento de baixa prioridade, corrigido em seguida.

| Apontamento | Onde | Correção |
|---|---|---|
| `user_id` ou `category_id` enviado como texto de 4.301 dígitos dava 500. O Python recusa converter texto com mais de 4.300 dígitos e lança `ValueError` antes da checagem de faixa. | projeto 3 | `parse_id` trata a falha de conversão como erro de validação: 400, sem gravar. A regra T11 do playbook passou a citar o caso. |

- **Testes:** criação e atualização com os dois campos, número de 4.301 dígitos no JSON, zeros à esquerda e o filtro de `/tasks/search` respondem 400; o caminho da URL responde 404; `null` continua desfazendo o vínculo, um id válido continua gravando, e as dez tarefas do seed ficam intactas. A baseline do projeto 3 repetiu as 54 respostas da versão anterior, exceto o horário do `/health`.

### Quarta revisão

Uma quarta revisão independente conferiu o commit `839af9c`, agora executando a skill por inteiro nos três projetos. O parecer foi "apto com ressalvas": todos os critérios de aceite atendidos, com dois achados médios e seis baixos. Todos foram reproduzidos aqui antes da correção.

| Achado | Onde | Correção | Commit |
|---|---|---|---|
| **M1.** Vinte cadastros simultâneos com o mesmo e-mail davam um 201, cinco 409 e catorze 500. O dado ficava íntegro. A skill gerava o mesmo defeito. | projeto 3 e skill | O model converte a violação de `UNIQUE` do e-mail em 409. A T12 ganhou a regra de unicidade. | `86f2832`, `b2861ee` |
| **M2.** Na execução da revisão, a Fase 3 deixou um anônimo trocar a senha de outro usuário. O código publicado já respondia 401. | skill | AP-11 e T05 exigem o token também para senha e situação da conta, com exemplo; a autorização vem antes do e-mail repetido. `validation.md` repete essas alterações sem token. | `b2861ee`, `ea63071` |
| **B1.** O bloco `PHASE 1` faltou em quatro execuções. A causa não foi comprovada (ver abaixo). | skill | A resposta final da Fase 2 começa pelo bloco, repetido se já tiver saído: no `claude -p`, só essa mensagem chega ao usuário. | `b0d312a` |
| **B2.** Texto com um surrogate isolado (`"a\ud800b"`) dava 500. | projetos 1 e 3, skill | 400 nos validadores de texto e no login. Regra na T11. | `86f2832`, `b2861ee` |
| **B3.** `"x@y.com\n"` era aceito como e-mail. | projeto 3 | `fullmatch` no lugar de `match`. | `86f2832` |
| **B4.** O README omitia ajustes manuais do projeto 3, falava em cerca de 1.900 linhas de skill e atribuía uma reexecução ao assistente em primeira pessoa. | README | Corrigido neste commit. | — |
| **B5.** No Git Bash, `claude "/refactor-arch"` vira um caminho e a skill não carrega. | README | "Como Executar" orienta o PowerShell ou digitar `/refactor-arch` na sessão, e avisa por que não usar `MSYS_NO_PATHCONV=1`. | — |
| **B6.** O `SKILL.md` mandava validar o boot depois de cada grupo de transformações, e nenhuma execução fazia isso. | skill | Teste de boot obrigatório, com banco descartável, numa chamada só dele, antes da rodada "depois". | `b2861ee`, `b1b88dc` |

- **Três correções precisaram de uma segunda volta.** Foram as execuções que mostraram isso:
  - **B1:** a primeira versão (`b2861ee`) mandava imprimir o bloco antes de abrir o catálogo, e o bloco faltou na resposta final nas três execuções medidas. Na única com a conversa inteira gravada, o bloco não aparece em mensagem nenhuma, e a resposta final diz que ele "já apareceu acima": o modelo acreditou ter impresso o bloco. A causa das omissões do parecer, gravadas só com a mensagem final, continua sem comprovação. A versão `b0d312a` não depende dela: exige o bloco na própria resposta final.
  - **M2:** na execução completa com `b2861ee`, a aplicação gerada respondia 401, mas a checagem da skill não provava. A repetição sem token reenvia o corpo depois da chamada com token, quando papel e situação já têm o valor novo, e a alteração vira um no-op com 200. A versão `ea63071` faz o plano devolver o valor original logo em seguida.
  - **B6:** com `ea63071`, o teste de boot veio antes da rodada "depois", mas encadeado com ela no mesmo comando (`|| exit 1`). A versão `b1b88dc` pede uma chamada de ferramenta só para o boot.
- **Testes nos projetos.**
  - **Projeto 3:**
    - em três rodadas de 20 cadastros simultâneos, um 201, dezenove 409, nenhum 500 e um usuário gravado;
    - em cinco rodadas de 10 alterações simultâneas, um 200 e nove 409;
    - o surrogate responde 400 em título, descrição, tags, nome, senha, categoria e nas duas entradas do login, sem gravar nada;
    - o e-mail com quebra de linha responde 400 no cadastro e na alteração;
    - `"Ação 🚀"` continua aceito.
  - **Projeto 1:** o surrogate responde 400 no produto, no cadastro e no login, e o texto válido continua aceito.
  - **Baselines:** 47 de 47 no projeto 1 e 54 de 54 no projeto 3, iguais às do `839af9c`, desconsiderando os campos gerados pelo relógio. As rotas continuam 19 e 22.
- **Execuções da skill.** Todas foram feitas em cópias descartáveis do repositório base (`6d1ce62`), pelo PowerShell, com `claude -p` e o modelo Claude Opus 5.6.
  - **Fases 1 e 2 com a versão `b0d312a`:** sete execuções, cinco no projeto 1 (três delas numa pasta abaixo de um `CLAUDE.md`) e uma em cada um dos outros. Nas sete, o bloco `PHASE 1` saiu na resposta final, antes do relatório, e a resposta terminou na pergunta. Nenhuma tentou gravar arquivo, e o `git status` não mudou. Os totais foram 24 ou 25 no projeto 1, 22 no projeto 2 e 18 no projeto 3.
  - **Execução completa no projeto 3, versão `b2861ee`:**
    - o teste de boot veio num comando próprio, antes da rodada "depois";
    - a rodada comparou 99 chamadas;
    - a aplicação gerada passou nos testes de M1, M2, B2 e B3 acima.
  - **Execução completa no projeto 3, versão `ea63071`:**
    - o bloco `PHASE 1` saiu na resposta final;
    - sem token, a skill obteve 401 em todas as mudanças reais, inclusive no cadastro com papel de administrador, e 200 só nas linhas que devolvem o valor original;
    - a aplicação gerada também passou nos testes de M1, M2, B2 e B3;
    - o teste de boot veio antes da rodada "depois" e a interromperia se falhasse, mas na mesma chamada da ferramenta, com `|| exit 1`.
  - **Execução completa no projeto 3, versão `b1b88dc`, a final:**
    - o bloco `PHASE 1` saiu na resposta final, e nada foi gravado antes do `y`;
    - o teste de boot veio numa chamada só dele, e a rodada "depois", na seguinte;
    - a rodada comparou 89 chamadas;
    - sem token, 401 em todas as mudanças reais, e 200 só nas duas linhas que devolvem o valor original;
    - a aplicação gerada passou nos testes de M1, M2, B2 e B3.
  - O código publicado não foi substituído pelo gerado nessas execuções, e os relatórios em `reports/` não mudaram.
- **Não testado:**
  - a Fase 3 da versão final nos projetos 1 e 2;
  - o modo interativo;
  - Linux e macOS.

## Como Executar

### Pré-requisitos

- Claude Code, a CLI da Anthropic, instalado e autenticado. Usado nas execuções: Claude Code no Windows 11.
- Python, para os projetos Flask. Testado com Python 3.12.
- Node.js, para o projeto Express. Testado com Node.js 24.14.0. O `--env-file` exige Node.js 20.6 ou mais recente.
- `git`, `bash` e `curl`. A validação da Fase 3 roda um script em bash; no Windows, o Git Bash que vem com o Git for Windows serve.
- Portas livres: 5000 para os projetos Flask e 3000 para o Express. Se a porta estiver ocupada, a skill para e avisa.

### Executar a skill

A skill já está em `.claude/skills/refactor-arch/` dentro de cada projeto. Para refazer a execução sobre o código original, use um clone novo do [repositório base](https://github.com/devfullcycle/mba-ia-refactor-projects-skill) e copie para dentro dele a pasta `.claude/` de cada projeto deste repositório. Neste repositório, os projetos já estão refatorados.

Em cada projeto, abra o Claude Code na pasta dele e chame a skill. No Windows, use o PowerShell:

```powershell
cd code-smells-project      # ou ecommerce-api-legacy, ou task-manager-api
claude "/refactor-arch"
```

Também funciona abrir o `claude` na pasta do projeto e digitar `/refactor-arch` na sessão. **No Git Bash, não passe o comando como argumento:** o Git Bash converte `/refactor-arch` no caminho `C:/Program Files/Git/refactor-arch`, e a skill não carrega. Não contorne com `MSYS_NO_PATHCONV=1`: a variável é herdada pelos comandos da Fase 3 e quebra o `taskkill //PID` com que o script de rodada encerra os servidores. O Git Bash continua necessário, mas só para a skill executar o script da Fase 3, o que ela faz sozinha.

1. A skill imprime a análise (Fase 1) e o relatório de auditoria (Fase 2) e pergunta `Proceed with refactoring (Phase 3)? [y/n]`. Até aqui, nada é gravado.
2. Responda `y` para refatorar: a skill grava o relatório em `reports/audit-project-N.md`, com o próximo número livre, e segue para a Fase 3. Qualquer outra resposta encerra sem gravar nada.
3. No fim, a skill imprime o bloco `PHASE 3: REFACTORING COMPLETE`, com a nova estrutura, as mudanças de comportamento, a validação e as pendências. Ela não faz commit.

### Rodar os projetos refatorados

Todos sobem em `127.0.0.1` por padrão. As variáveis de cada projeto estão no `.env.example` dele. Para usar as rotas administrativas, defina `ADMIN_TOKEN` e envie `Authorization: Bearer <token>`.

**`code-smells-project`** (porta 5000). O `.env` não é carregado automaticamente: defina as variáveis no ambiente.

```bash
cd code-smells-project
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
ADMIN_TOKEN=troque-este-token python app.py
```

**`ecommerce-api-legacy`** (porta 3000, banco em memória com seed no boot).

```bash
cd ecommerce-api-legacy
npm install
ADMIN_TOKEN=troque-este-token npm start
# ou, com um arquivo .env: node --env-file=.env src/app.js
```

**`task-manager-api`** (porta 5000). Aqui o `.env` é carregado automaticamente.

```bash
cd task-manager-api
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python seed.py                                       # apaga os dados atuais e grava os de exemplo
ADMIN_TOKEN=troque-este-token python app.py
```

No PowerShell, defina a variável antes do comando: `$env:ADMIN_TOKEN = "troque-este-token"; python app.py`.

### Validar a refatoração

1. **A aplicação sobe.** O log mostra `Running on http://127.0.0.1:5000` nos projetos Flask e `"msg":"server.started","host":"127.0.0.1"` no Express, sem erro.
2. **Os endpoints originais respondem.** Exemplos:

   ```bash
   curl -i http://127.0.0.1:5000/produtos                                # projeto 1: 200
   curl -i -X POST http://127.0.0.1:3000/api/checkout \
        -H "Content-Type: application/json" \
        -d '{"usr":"Ana","eml":"ana@exemplo.com","pwd":"s3nha","c_id":1,"card":"4111111111111111"}'  # projeto 2: 200
   curl -i http://127.0.0.1:5000/tasks                                   # projeto 3: 200
   ```

   O arquivo `ecommerce-api-legacy/api.http` traz as demais chamadas do projeto 2.
3. **As rotas administrativas exigem o token.** Sem o cabeçalho, a resposta é 401; com ele, é a resposta normal:

   ```bash
   curl -i http://127.0.0.1:5000/relatorios/vendas                                            # projeto 1: 401
   curl -i -H "Authorization: Bearer troque-este-token" http://127.0.0.1:5000/relatorios/vendas  # projeto 1: 200
   ```

4. **A comparação completa** está no bloco final da Fase 3, que a skill imprime ao terminar. Ele traz a tabela de cada chamada antes e depois e a justificativa de cada diferença.
5. **Os relatórios** de auditoria ficam em `reports/`. A pendência de cada projeto está listada em Resultados.
