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
