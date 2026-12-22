# Audit Report — task-manager-api

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0
Files:   15 analyzed | ~1158 lines of code
Date:    2026-12-21

## Summary
CRITICAL: 4 | HIGH: 3 | MEDIUM: 8 | LOW: 4

## Findings

### [CRITICAL] Hardcoded Credentials (AP-02)
File: app.py:13
File: services/notification_service.py:9-10
Description: A SECRET_KEY do Flask ('super-secret-key-123') e o usuário e a senha do SMTP ('taskmanager@gmail.com' / 'senha123') são literais no código. O serviço de e-mail não é usado, mas a credencial continua exposta no repositório.
Impact: Quem lê o repositório ou o histórico do git obtém os segredos. Trocar um deles exige alterar código e publicar de novo.
Recommendation: Ler os segredos do ambiente em um módulo de configuração, criar .env.example sem valores reais e trocar os já expostos (T02).

### [CRITICAL] Sensitive Data Exposure (AP-03)
File: models/user.py:21
File: routes/user_routes.py:33, 85, 129, 209
Description: User.to_dict() inclui o campo password (o hash). O resultado é devolvido por GET /users/<id>, POST /users, PUT /users/<id> e POST /login.
Impact: Qualquer pessoa percorre os ids em GET /users/<id>, sem login, e coleta os hashes. Como são MD5 sem salt (AP-04), senhas fracas são recuperadas rapidamente.
Recommendation: Remover password da serialização de User (T03).

### [CRITICAL] Insecure Password Storage (AP-04)
File: models/user.py:27-32
Description: set_password e check_password usam hashlib.md5 sem salt. A comparação é feita com ==. O seed grava as senhas pelo mesmo método.
Impact: MD5 é rápido e, sem salt, senhas iguais geram hashes iguais. Um vazamento do banco ou a exposição do AP-03 permite recuperar senhas por dicionário.
Recommendation: Usar werkzeug.security.generate_password_hash e check_password_hash, já instalados com o Flask, com um caminho de migração para os hashes MD5 existentes (T04).

### [CRITICAL] Unauthenticated Admin/Destructive Endpoint (AP-05)
File: routes/user_routes.py:134-151
Description: DELETE /users/<id> não verifica a identidade de quem chama e apaga também todas as tasks do usuário (linhas 140-142).
Impact: Qualquer pessoa com acesso à porta apaga qualquer conta, inclusive a de administrador, junto com as tasks dela.
Recommendation: Exigir token de administrador lido do ambiente; sem o token, responder 401 (T05).

### [HIGH] Business Logic in the Wrong Layer (AP-07)
File: routes/task_routes.py:11-63, 65-83, 85-154, 156-223, 240-271, 273-299
File: routes/user_routes.py:42-90, 92-132, 153-183, 185-211
File: routes/report_routes.py:12-101, 103-155, 157-223
Description: Os handlers concentram validação, regra de atraso, cálculo de taxa de conclusão, autenticação e consultas. O CRUD de categorias está dentro de report_routes.py. Task.is_overdue(), Task.validate_status(), Task.validate_priority() e as funções de utils/helpers.py já existem e não são chamados por nenhuma rota.
Impact: As camadas existem só na aparência: nenhuma regra pode ser testada ou reutilizada fora do HTTP, e as versões do model podem divergir das que de fato executam.
Recommendation: Criar controllers por recurso (tasks, users, categories, reports), reaproveitar as regras do model e deixar nas rotas só a tradução de HTTP (T07).

### [HIGH] Insecure Configuration Hardcoded (AP-10)
File: app.py:11, 15, 34
Description: app.run(debug=True, host='0.0.0.0', port=5000), CORS(app) sem lista de origens e URI do banco literal.
Impact: O depurador do Werkzeug fica acessível pela rede e as páginas de erro mostram código e stack trace. Qualquer site pode chamar a API pelo navegador do usuário.
Recommendation: Ler debug, host, porta, origens do CORS e URI do ambiente, com padrões seguros: debug desligado e 127.0.0.1 (T02).

### [HIGH] Missing or Fake Authorization (AP-11)
File: routes/user_routes.py:52, 71-78, 114-125, 210
Description: O login devolve 'fake-jwt-token-' + id, que nenhuma rota verifica. POST e PUT /users aceitam role 'admin' ou 'manager' vindo do corpo. O PUT também troca a senha e o campo active de qualquer usuário. As demais rotas de escrita (tasks e categorias) também não exigem identidade.
Impact: Um anônimo cria um administrador, promove a própria conta ou assume a conta de outra pessoa trocando a senha dela. O token é previsível a partir do id.
Recommendation: Exigir token de administrador para atribuir papel privilegiado, no POST e no PUT, e para alterar senha ou active (T05). A autenticação completa, com token assinado e sessão, é decisão de produto e fica como pendência.

### [MEDIUM] Multi-step Operation Without Transaction (AP-09)
File: seed.py:11-14, 37, 63, 92
Description: O seed apaga as três tabelas e confirma (linha 14), depois insere usuários, categorias e tasks com um commit para cada grupo, sem rollback. Severidade reduzida de HIGH para MEDIUM porque é um script manual de carga de exemplo, fora do caminho das requisições.
Impact: Uma falha no meio deixa o banco sem os dados anteriores e com a carga incompleta.
Recommendation: Usar flush() para obter os ids e um único commit no fim, com rollback em caso de erro (T09).

### [MEDIUM] Tight Coupling Without Dependency Injection (AP-12)
File: services/notification_service.py:5-10, 15-20
File: app.py:9-31
Description: NotificationService fixa host, porta e credenciais no construtor e cria a conexão smtplib.SMTP dentro de send_email. Em app.py, a aplicação é montada no nível do módulo, com db.create_all() no import, sem create_app(). Severidade reduzida de HIGH para MEDIUM: o serviço é código morto, e o efeito de app.py se limita a testes e configuração.
Impact: Não dá para testar o envio sem um servidor SMTP real, nem criar a aplicação com outro banco. Importar app já cria tabelas no banco padrão.
Recommendation: Criar create_app(settings) como composition root e, se o serviço for mantido, injetar a configuração e o cliente SMTP (T08).

### [MEDIUM] N+1 Queries (AP-13)
File: routes/task_routes.py:42, 51, 275-281
File: routes/user_routes.py:22
File: routes/report_routes.py:19-30, 56, 163
Description: GET /tasks busca usuário e categoria dentro do laço. GET /users carrega as tasks de cada usuário só para contar. GET /reports/summary consulta as tasks de cada usuário, e GET /categories conta por categoria. As contagens por status e prioridade são consultas separadas, e as estatísticas ainda carregam a tabela inteira de tasks.
Impact: O número de consultas cresce com os usuários e as categorias. O resumo faz 16 consultas fixas mais uma por usuário.
Recommendation: Usar joinedload para as relações e GROUP BY para as contagens (T10).

### [MEDIUM] Missing Input Validation (AP-14)
File: routes/task_routes.py:96, 113, 142, 167, 182, 211, 261, 264
File: routes/user_routes.py:61, 64, 103, 106, 115, 125
File: routes/report_routes.py:179-180, 196-202
Description: Os tipos não são conferidos: priority texto é comparado com número, title nulo ou numérico vai para len(), tags com itens não textuais vai para join(), e priority e user_id da busca passam por int() sem proteção. O PUT de usuário aceita name vazio. O PUT de categoria não trata corpo nulo. A cor não é validada, embora is_valid_color exista em utils/helpers.py:52.
Impact: Entradas erradas do cliente, como GET /tasks/search?priority=abc, geram erro 500 em vez de 400. Nomes vazios e cores inválidas são gravados.
Recommendation: Validar tipo, faixa e formato no controller, com os mesmos validadores no POST e no PUT (T11).

### [MEDIUM] Scattered or Swallowed Error Handling (AP-15)
File: routes/task_routes.py:62, 137, 151, 204, 221, 236
File: routes/user_routes.py:87, 130, 149
File: routes/report_routes.py:186, 207, 221
File: utils/helpers.py:46, 49, 88
File: services/notification_service.py:23
Description: O bloco try/except com rollback e resposta 500 é repetido nos handlers, muitas vezes com except nu e sem registrar a causa. Nenhum errorhandler está registrado.
Impact: Falhas de banco e erros de programação viram "Erro interno" sem rastro, o que dificulta o diagnóstico. O except nu captura até SystemExit e KeyboardInterrupt.
Recommendation: Criar erros de domínio e um handler central, que faz rollback, registra a causa e responde em JSON (T12).

### [MEDIUM] Duplicated Code (AP-16)
File: routes/task_routes.py:17-28, 30-39, 71-80, 96-114, 167-184, 283-287, 296
File: routes/user_routes.py:61, 106, 162-169, 171-180
File: routes/report_routes.py:33-36, 67, 132-135, 151
File: models/task.py:23-36, 38-60
File: utils/helpers.py:14-23, 57-108
Description: A regra de atraso aparece em seis pontos das rotas, além de Task.is_overdue(). A serialização de task é refeita campo a campo, a validação de task é copiada entre POST e PUT, a expressão regular de e-mail aparece três vezes, e o cálculo de percentual, quatro.
Impact: Uma mudança de regra precisa ser feita em vários lugares. Já há divergência: a mensagem de data inválida é diferente no POST (linha 138) e no PUT (linha 205).
Recommendation: Manter uma versão de cada regra no model ou no controller e usá-la em todos os pontos (T07).

### [MEDIUM] Deprecated API Usage (AP-17)
File: models/category.py:11
File: models/task.py:15, 16, 52
File: models/user.py:14
File: routes/task_routes.py:31, 42, 51, 67, 72, 117, 122, 158, 188, 195, 215, 227, 285
File: routes/user_routes.py:29, 94, 136, 155, 172
File: routes/report_routes.py:35, 42, 45, 71, 105, 133, 192, 213
File: seed.py:66, 67, 69, 70, 74
File: services/notification_service.py:35
File: utils/helpers.py:38
Description: datetime.utcnow() é obsoleto desde o Python 3.12 (a máquina tem 3.12.0) e Model.query.get() é legado no SQLAlchemy 2.x, exigido pelo flask-sqlalchemy 3.1.1.
Impact: O código emite avisos de obsolescência e pode quebrar em atualizações futuras do Python ou do SQLAlchemy.
Recommendation: Usar datetime.now(timezone.utc), mantendo UTC sem fuso no banco, e db.session.get(Model, id) (T13).

### [MEDIUM] Inconsistent Response Contract (AP-19)
File: app.py:9-31
File: routes/task_routes.py:87, 162
File: routes/user_routes.py:44, 98, 187
File: routes/report_routes.py:169, 196
Description: Os handlers respondem erros como {'error': ...}, mas a aplicação não registra handlers para os erros do framework. Rota inexistente, método não permitido, JSON malformado, Content-Type errado (rejeitado por get_json()) e exceções não tratadas saem em HTML.
Impact: O cliente precisa tratar dois formatos de erro e falha ao interpretar HTML como JSON.
Recommendation: Registrar handlers centrais para HTTPException e Exception com o formato {'error': ...}, mantendo os status (T12).

### [LOW] Print/Console Logging (AP-21)
File: routes/task_routes.py:149, 153, 219, 234
File: routes/user_routes.py:83, 89, 147
File: services/notification_service.py:21, 24
File: utils/helpers.py:39, 41
Description: Operações e erros são registrados com print(), sem nível nem formato. Os print() do seed.py não entram: são a saída esperada de um script de linha de comando.
Impact: Não dá para filtrar por severidade nem ajustar o nível de log por ambiente.
Recommendation: Usar logging, com o nível lido do ambiente (T15).

### [LOW] Magic Numbers and Strings (AP-22)
File: routes/task_routes.py:96, 99, 110, 113, 167, 169, 177, 182
File: routes/user_routes.py:64, 71, 115, 120
File: routes/report_routes.py:24-28, 45, 129
File: models/task.py:39, 46
Description: Limites de título, senha e prioridade, listas de status e papéis, a janela de 7 dias e o corte de alta prioridade são literais soltos. Parte deles já tem constante em utils/helpers.py:110-116, que ninguém usa.
Impact: Alterar um limite ou acrescentar um status exige localizar todas as cópias.
Recommendation: Centralizar em constantes nomeadas e usá-las em todos os pontos (T16).

### [LOW] Unused Imports and Dead Code (AP-23)
File: app.py:7
File: models/task.py:3, 38-60
File: models/user.py:34-38
File: routes/task_routes.py:7
File: routes/user_routes.py:6
File: routes/report_routes.py:7-8
File: services/notification_service.py:1-48
File: utils/helpers.py:1-116
File: requirements.txt:4-6
Description: Há imports sem uso: os, sys e json em app.py; json, os, sys e time em task_routes.py; hashlib e json em user_routes.py; json, format_date e calculate_percentage em report_routes.py; json em models/task.py; os, json, sys, math e hashlib em helpers.py. NotificationService, os métodos de Task citados e User.is_admin nunca são chamados. Nada de helpers.py é usado pela aplicação. marshmallow, requests e python-dotenv não são importados.
Impact: O código morto sugere recursos que não existem, como a notificação por e-mail, e as dependências sem uso aumentam a manutenção.
Recommendation: Passar a usar o que é útil (is_overdue, validadores, constantes) e remover o restante (T16).

### [LOW] Poor Naming (AP-24)
File: routes/report_routes.py:24-28
File: models/task.py:45
File: models/category.py:14
File: seed.py:16, 23, 30, 39, 45, 51, 57
Description: Há nomes que não dizem o que guardam: p1 a p5 para contagens por prioridade, o parâmetro p em validate_priority, d para o dicionário serializado e u1 a u3 e c1 a c4 no seed.
Impact: A leitura exige voltar à definição para entender cada variável.
Recommendation: Renomear apenas variáveis internas, sem tocar nos campos da API (T16).

## Deprecated APIs
- models/category.py:11; models/task.py:15, 16, 52; models/user.py:14; routes/task_routes.py:31, 72, 215, 285; routes/user_routes.py:172; routes/report_routes.py:35, 42, 45, 71, 133; seed.py:66, 67, 69, 70, 74; services/notification_service.py:35; utils/helpers.py:38 — datetime.utcnow() → datetime.now(timezone.utc) (AP-17)
- routes/task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227; routes/user_routes.py:29, 94, 136, 155; routes/report_routes.py:105, 192, 213 — Model.query.get(id) → db.session.get(Model, id) (AP-17)
- Detecção estática. O SQLAlchemy não está fixado no requirements.txt; a versão 2.x foi inferida do flask-sqlalchemy 3.1.1. A conferência em execução acontece na Fase 3.

================================
Total: 19 findings
================================
```
