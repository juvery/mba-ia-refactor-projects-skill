# Audit Report — ecommerce-api-legacy

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js) + Express 4.22.1
Files:   3 analyzed | ~180 lines of code
Date:    2026-12-21

## Summary
CRITICAL: 5 | HIGH: 6 | MEDIUM: 7 | LOW: 4

## Findings

### [CRITICAL] Hardcoded Credentials (AP-02)
File: src/utils.js:2-4
Description: O objeto config traz literais o usuário do banco (dbUser), a senha de produção (dbPass) e a chave do gateway de pagamento (paymentGatewayKey, com prefixo pk_live_).
Impact: Quem lê o repositório ou o histórico do git obtém as credenciais. Trocar uma chave exige alterar código e publicar de novo.
Recommendation: Ler os segredos de variáveis de ambiente em um módulo de configuração, criar .env.example sem valores reais e trocar as credenciais já expostas (T02).

### [CRITICAL] Sensitive Data Exposure (AP-03)
File: src/AppManager.js:45
Description: O checkout grava em log o número completo do cartão e a chave do gateway: console.log(`Processando cartão ${cc} na chave ${config.paymentGatewayKey}`).
Impact: Todo checkout que chega ao pagamento deixa cartão e chave em texto puro na saída do processo e em qualquer coletor de logs.
Recommendation: Remover cartão e chave do log; se for preciso rastrear, registrar só os 4 últimos dígitos (T03).

### [CRITICAL] Insecure Password Storage (AP-04)
File: src/utils.js:17-23
File: src/AppManager.js:18, 68
Description: badCrypto repete os 2 primeiros caracteres do base64 da senha e corta em 10, sem salt. O seed grava a senha '123' em texto puro. Sem pwd no corpo, a conta nova recebe a senha padrão "123456".
Impact: O resultado depende só dos 12 primeiros bits da senha, com no máximo 4096 valores possíveis. Senhas com o mesmo começo colidem, e o valor gravado revela esse começo. Contas criadas sem senha ficam com uma senha conhecida.
Recommendation: Usar crypto.scrypt com salt aleatório por usuário, aplicar o hash também no seed e eliminar a senha padrão conhecida (T04).

### [CRITICAL] Unauthenticated Admin/Destructive Endpoint (AP-05)
File: src/AppManager.js:80-129, 131-137
Description: GET /api/admin/financial-report e DELETE /api/users/:id não verificam a identidade de quem chama. Não há middleware de autenticação em src/app.js.
Impact: Qualquer pessoa com acesso à porta lê o faturamento e os nomes dos alunos com os valores pagos, e apaga qualquer usuário pelo id.
Recommendation: Exigir token de administrador, lido do ambiente, em um middleware aplicado às duas rotas; sem o token, responder 401 (T05).

### [CRITICAL] God Class / God Module (AP-06)
File: src/AppManager.js:4-139
Description: A classe AppManager abre o banco, cria o schema, insere os seeds, registra as rotas, valida a entrada, decide o pagamento, grava matrículas e auditoria e monta o relatório financeiro.
Impact: Qualquer mudança passa pelo mesmo arquivo, e nenhuma regra pode ser testada sem subir o Express e o SQLite.
Recommendation: Separar em config, database, models, controllers, routes e middlewares, com um composition root (T06).

### [HIGH] Business Logic in the Wrong Layer (AP-07)
File: src/AppManager.js:28-78, 80-129
Description: A aprovação do cartão, a criação do usuário, a matrícula, o pagamento e a auditoria ficam no handler do checkout. A regra de receita (somar só pagamentos 'PAID') fica no handler do relatório.
Impact: As regras dependem de req e res: não podem ser reutilizadas nem testadas fora do HTTP.
Recommendation: Levar as regras para controllers e models e deixar nas rotas só a tradução de HTTP (T07).

### [HIGH] Global Mutable State (AP-08)
File: src/utils.js:9-10, 14, 25
File: src/AppManager.js:59
Description: globalCache é um objeto de módulo que recebe uma chave por usuário a cada checkout e nunca é lido nem limpo. totalRevenue é um contador global exportado por valor e nunca atualizado.
Impact: A memória cresce com o número de usuários, sem benefício. Quem usar totalRevenue lerá sempre 0.
Recommendation: Remover o cache sem leitor e o contador; se surgir uso real, encapsular o estado em um objeto injetado e com limite (T08).

### [HIGH] Multi-step Operation Without Transaction (AP-09)
File: src/AppManager.js:43-63, 69-72
Description: O checkout insere usuário, matrícula, pagamento e auditoria em comandos soltos, sem BEGIN, COMMIT ou ROLLBACK. O usuário é inserido (linha 69) antes da decisão do pagamento (linhas 46-48).
Impact: Se o INSERT do pagamento falhar, a matrícula fica gravada sem pagamento. Um cartão recusado deixa no banco o usuário recém-criado.
Recommendation: Decidir o pagamento antes de gravar e executar as gravações em uma única transação, com rollback no erro (T09).

### [HIGH] Missing or Fake Authorization (AP-11)
File: src/AppManager.js:40, 66, 73-75
Description: Se o e-mail já existe, o checkout usa a conta encontrada e ignora o campo pwd: a senha nunca é conferida. A API não tem login nem sessão.
Impact: Quem souber o e-mail de um usuário cria matrículas e pagamentos em nome dele.
Recommendation: Autenticação completa é decisão de produto: proteger as rotas administrativas agora e registrar a identidade no checkout como pendência (T05).

### [HIGH] Tight Coupling Without Dependency Injection (AP-12)
File: src/AppManager.js:2, 7
File: src/app.js:8-10
Description: O construtor de AppManager cria a própria conexão (new sqlite3.Database(':memory:')) e a classe importa configuração e utilitários concretos. src/app.js não tem como passar outra conexão.
Impact: Não dá para trocar o banco por ambiente nem usar uma conexão de teste sem alterar a classe.
Recommendation: Criar a conexão no composition root e passá-la pelo construtor a models e controllers (T08).

### [HIGH] Missing Input Validation (AP-14)
File: src/AppManager.js:29-35, 46, 68, 132
File: src/utils.js:20
Description: O checkout só verifica se os campos existem; tipo e formato de e-mail, cartão, senha e id não são checados. cc.startsWith (linha 46) e Buffer.from(pwd) (utils.js:20) lançam TypeError quando recebem número, dentro de um callback do banco. Severidade elevada de MEDIUM para HIGH: pela leitura do código, a exceção escapa do tratamento do Express e pode derrubar o processo.
Impact: Um único POST anônimo com "card": 4111 pode encerrar a API e, como o banco é em memória, apagar todos os dados.
Recommendation: Validar tipo e formato na entrada, antes de acessar o banco, e responder 400 (T11).

### [MEDIUM] Insecure Configuration Hardcoded (AP-10)
File: src/utils.js:6
File: src/app.js:12
File: src/AppManager.js:7
Description: A porta 3000 e o banco ':memory:' são fixos no código, e app.listen(config.port) não informa host, o que abre a porta em todas as interfaces. Severidade reduzida de HIGH para MEDIUM: não há modo debug nem CORS aberto.
Impact: A API fica acessível pela rede, inclusive as rotas sem autenticação, e os dados somem a cada reinício, sem opção de configurar outro banco.
Recommendation: Ler host, porta e caminho do banco do ambiente, com 127.0.0.1 como host padrão (T02).

### [MEDIUM] N+1 Queries (AP-13)
File: src/AppManager.js:83, 89-92, 102-106
Description: O relatório faz uma consulta de matrículas por curso e, para cada matrícula, uma de usuário e outra de pagamento: 1 + C + 2E consultas para C cursos e E matrículas.
Impact: Com 50 cursos e 1.000 matrículas são 2.051 consultas por chamada.
Recommendation: Buscar tudo em uma consulta com LEFT JOIN e agrupar o resultado em memória (T10).

### [MEDIUM] Scattered or Swallowed Error Handling (AP-15)
File: src/AppManager.js:38, 41, 51, 55, 57, 70, 84, 92-93, 104, 106, 133
File: src/app.js:5-10
Description: Cada callback trata o erro à sua maneira. As linhas 57, 92, 104, 106 e 133 recebem err e o ignoram; a linha 38 responde 404 para erro de banco. Não há middleware de erro, e nenhuma causa é registrada em log.
Impact: Falhas de banco viram sucesso, 404 ou dado incompleto no relatório. Na linha 93, um erro deixa enrollments indefinido e o acesso a .length lança exceção.
Recommendation: Propagar os erros para um middleware central, que registra a causa e responde em um formato único (T12).

### [MEDIUM] Deprecated API Usage (AP-17)
File: package-lock.json:37, 164, 767, 831, 1078, 1482, 1573, 1722, 2117
Description: O lockfile marca 9 pacotes transitivos como obsoletos: @npmcli/move-file, are-we-there-yet, gauge, glob, inflight, npmlog, prebuild-install, rimraf e tar. Todos vêm de sqlite3 5.1.7. No código da aplicação não há API obsoleta da tabela.
Impact: São pacotes sem manutenção; os avisos de glob e tar no próprio lockfile citam vulnerabilidades conhecidas.
Recommendation: Atualizar o sqlite3 para uma versão que não os traga, depois de confirmar no npm que ela existe e é compatível (T13).

### [MEDIUM] Inconsistent State / False Success (AP-18)
File: src/AppManager.js:131-137
Description: DELETE /api/users/:id apaga só o usuário e deixa matrículas e pagamentos órfãos, como a própria resposta admite. Responde 200 mesmo quando o id não existe ou o comando falha.
Impact: O relatório passa a mostrar alunos 'Unknown', e o cliente não distingue exclusão feita de exclusão que não ocorreu.
Recommendation: Tratar os registros dependentes na mesma transação e verificar this.changes, com 404 para id inexistente (T09).

### [MEDIUM] Inconsistent Response Contract (AP-19)
File: src/AppManager.js:35, 38, 41, 48, 51, 55, 60, 70, 84, 87, 98, 121, 135
Description: O checkout e o relatório respondem JSON no sucesso, mas todos os erros e a exclusão respondem texto puro com res.send.
Impact: O cliente precisa de dois tratamentos de resposta, e um parser JSON falha justamente nos erros.
Recommendation: Padronizar os erros em JSON pelo middleware central (T12).

### [MEDIUM] Callback Nesting (Pyramid of Doom) (AP-20)
File: src/AppManager.js:37-77, 83-128
Description: O checkout e o relatório aninham callbacks em vários níveis. O relatório controla o fim com contadores manuais (coursesPending, enrPending) e repete o bloco de encerramento nas linhas 96-98 e 119-121.
Impact: O fluxo é difícil de seguir e de alterar, um contador errado deixa a requisição sem resposta, e a ordem de cursos e alunos no relatório depende de qual consulta termina antes.
Recommendation: Encapsular o sqlite3 em Promises e reescrever os fluxos com async/await (T14).

### [LOW] Print/Console Logging (AP-21)
File: src/app.js:13
File: src/AppManager.js:45
File: src/utils.js:13
Description: Todo o log da aplicação sai por console.log, sem nível nem data.
Impact: Não dá para filtrar por gravidade nem separar erro de informação.
Recommendation: Usar um logger simples com nível e data, feito com a biblioteca padrão (T15).

### [LOW] Magic Numbers and Strings (AP-22)
File: src/AppManager.js:46, 48, 68, 108
File: src/utils.js:19, 20, 22
Description: O prefixo "4" decide a aprovação do cartão. Os status "PAID" e "DENIED", a senha "123456" e os números 10000, 2 e 10 do hash estão soltos no código.
Impact: A regra de aprovação fica escondida em um literal, e os status repetidos podem divergir.
Recommendation: Extrair constantes nomeadas para os status e para a regra de aprovação (T16).

### [LOW] Unused Imports and Dead Code (AP-23)
File: src/AppManager.js:2
File: src/utils.js:2-3, 5, 10, 25
Description: totalRevenue é importado e nunca usado. dbUser, dbPass e smtpUser não são lidos em lugar nenhum. globalCache é exportado e ninguém o importa.
Impact: Sugere recursos que não existem e mantém no código uma senha que nem é usada.
Recommendation: Remover os símbolos sem uso (T16).

### [LOW] Poor Naming (AP-24)
File: src/AppManager.js:4, 29-33, 89, 102
File: src/utils.js:12, 17
Description: Variáveis como u, e, p, cid, cc, c e enr, e nomes como AppManager, logAndCache e badCrypto, não dizem o que representam. O contrato usa campos abreviados (usr, eml, pwd, c_id).
Impact: A leitura do checkout exige decorar abreviações.
Recommendation: Renomear só os nomes internos e manter os campos da API, para não quebrar clientes (T16).

## Deprecated APIs
- package-lock.json:37 — @npmcli/move-file 1.1.2 → @npmcli/fs, via atualização do sqlite3 (AP-17)
- package-lock.json:164 — are-we-there-yet 3.0.1 → sem substituto indicado; eliminar via atualização do sqlite3 (AP-17)
- package-lock.json:767 — gauge 4.0.4 → sem substituto indicado; eliminar via atualização do sqlite3 (AP-17)
- package-lock.json:831 — glob 7.2.3 → versão atual do glob, via atualização do sqlite3 (AP-17)
- package-lock.json:1078 — inflight 1.0.6 → lru-cache, via atualização do sqlite3 (AP-17)
- package-lock.json:1482 — npmlog 6.0.2 → sem substituto indicado; eliminar via atualização do sqlite3 (AP-17)
- package-lock.json:1573 — prebuild-install 7.1.3 → sem substituto indicado; eliminar via atualização do sqlite3 (AP-17)
- package-lock.json:1722 — rimraf 3.0.2 → rimraf 4 ou superior, via atualização do sqlite3 (AP-17)
- package-lock.json:2117 — tar 6.2.1 → versão atual do tar, via atualização do sqlite3 (AP-17)

Código da aplicação: None detected. Versões conferidas: Node.js 24.14.0 (instalado nesta máquina), Express 4.22.1 e sqlite3 5.1.7 (resolvidos no package-lock.json). A detecção foi estática; a conferência em execução, com avisos ligados, acontece na Fase 3.

================================
Total: 22 findings
================================
```
