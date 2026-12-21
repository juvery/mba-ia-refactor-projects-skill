# Audit Report — code-smells-project

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   4 analyzed | ~780 lines of code
Date:    2026-12-21

## Summary
CRITICAL: 8 | HIGH: 7 | MEDIUM: 6 | LOW: 4

## Findings

### [CRITICAL] SQL Injection (AP-01)
File: models.py:28, 47-50, 57-61, 68, 92, 109-111, 126-129, 140, 148-151, 155, 157-161, 163-166, 174, 188, 192, 220, 224, 279-281, 289-299
Description: Todas as consultas com valor variável são montadas por concatenação. Os casos exploráveis pela requisição são o login (109-111), a busca (289-299), o cadastro de produto e de usuário (47-50, 57-61, 126-129) e o pedido, cujos produto_id e usuario_id vêm do JSON sem checagem de tipo (140, 148-151). As linhas 28, 68, 92 e 174 recebem inteiros já convertidos pela rota, 188, 192, 220 e 224 usam valores lidos do banco e 279-281 recebe um status já filtrado por lista: o risco imediato é menor, mas o padrão é o mesmo.
Impact: Um login com e-mail "admin@loja.com' --" e qualquer senha entra como administrador. Um UNION no parâmetro q da busca devolve as senhas da tabela usuarios. Um texto legítimo com apóstrofo quebra o cadastro com erro 500.
Recommendation: Usar placeholders (?) em todas as consultas e passar os valores separados, inclusive nos filtros opcionais da busca (T01).

### [CRITICAL] SQL Injection (AP-01)
File: app.py:59-78
Description: POST /admin/query executa com cursor.execute(query) o texto SQL recebido no campo "sql" do corpo (linhas 62 e 69). Aqui a execução de SQL arbitrário é a própria função da rota, por isso o finding é separado do anterior.
Impact: Qualquer cliente que alcance a porta lê, altera ou apaga o banco inteiro com uma única requisição.
Recommendation: Manter a rota no contrato, mas só atrás do token de administrador (T05). Parametrizar não resolve este caso. Removê-la de vez é decisão de produto.

### [CRITICAL] Hardcoded Credentials (AP-02)
File: app.py:7
File: controllers.py:289
Description: A SECRET_KEY "minha-chave-super-secreta-123" está literal no código e repetida no handler de health.
Impact: Quem tem acesso ao repositório tem a chave que assina sessões do Flask. A troca exige alterar código em dois lugares, e o valor continua no histórico do git.
Recommendation: Ler a chave do ambiente em um módulo de configuração, documentar em .env.example e trocar o valor atual (T02).

### [CRITICAL] Sensitive Data Exposure (AP-03)
File: models.py:83, 99
Description: get_todos_usuarios e get_usuario_por_id incluem o campo "senha" no resultado, devolvido por GET /usuarios e GET /usuarios/<id> (controllers.py:128-144), sem autenticação.
Impact: Uma única chamada a GET /usuarios entrega e-mail e senha em texto puro de todos os usuários, inclusive do administrador.
Recommendation: Remover a senha da serialização de usuário, em um único serializador (T03). O campo some da resposta: é mudança de comportamento intencional.

### [CRITICAL] Sensitive Data Exposure (AP-03)
File: controllers.py:285-289
Description: GET /health, público, devolve secret_key, db_path, debug e ambiente. Os valores são literais: "ambiente" diz "producao" e "debug" diz True independentemente da configuração real.
Impact: Expõe a chave de assinatura de sessão e detalhes internos a qualquer visitante, e ainda informa um estado que pode não ser verdadeiro.
Recommendation: Devolver só status, conexão, contagens e versão (T03). Os quatro campos saem da resposta: é mudança de comportamento intencional.

### [CRITICAL] Insecure Password Storage (AP-04)
File: models.py:109-111, 126-129
File: database.py:76-78
Description: A senha é gravada como recebida, e o login a compara em texto puro dentro da consulta SQL. O seed grava senhas literais e fracas (admin123, 123456, senha123).
Impact: Qualquer leitura do banco revela todas as senhas. O administrador nasce com uma senha conhecida e publicada no repositório.
Recommendation: Gravar com werkzeug.security.generate_password_hash e comparar com check_password_hash, inclusive no seed. Prever a conversão das senhas já existentes em loja.db (T04).

### [CRITICAL] Unauthenticated Admin/Destructive Endpoint (AP-05)
File: app.py:28, 47-57, 59-78
File: controllers.py:257-262
Description: POST /admin/reset-db (apaga as quatro tabelas), POST /admin/query (executa SQL recebido) e GET /relatorios/vendas (faturamento) não verificam identidade.
Impact: Um POST sem corpo e sem credencial apaga todos os dados da loja. O faturamento fica público.
Recommendation: Exigir token de administrador nas três rotas. Sem o token, a resposta passa a ser 401: é mudança de comportamento intencional (T05).

### [CRITICAL] God Class / God Module (AP-06)
File: models.py:1-314
File: app.py:1-88
Description: models.py reúne o SQL de produtos, usuários, pedidos e relatórios, a serialização, o controle de estoque e a regra de desconto. app.py mistura configuração, tabela de rotas, handlers com SQL direto (47-78) e inicialização do servidor.
Impact: Qualquer mudança em um domínio mexe no arquivo de todos os outros, e nenhuma regra pode ser testada sem banco e sem a aplicação inteira.
Recommendation: Separar por recurso em models, controllers e views (Blueprints), com app.py só como ponto de entrada (T06).

### [HIGH] Business Logic in the Wrong Layer (AP-07)
File: controllers.py:28-54, 72-90, 208-210, 242-250, 264-274
File: models.py:256-262
File: app.py:47-78
Description: Os handlers HTTP acumulam validação de produto, lista de status válidos, notificações e SQL direto (health_check). A regra de desconto por faixa de faturamento está dentro da função de acesso a dados do relatório, e as rotas /admin fazem SQL no próprio handler.
Impact: As regras não podem ser reutilizadas nem testadas fora do Flask, e a mesma regra acaba copiada ou divergente entre rotas.
Recommendation: Deixar a view só com HTTP, levar regras e orquestração para o controller e o SQL para o model (T07).

### [HIGH] Global Mutable State (AP-08)
File: database.py:4-11, 86
Description: db_connection é uma variável de módulo preenchida com "global" na primeira chamada, aberta com check_same_thread=False e compartilhada por todas as requisições, que o servidor do Flask atende em threads.
Impact: Requisições simultâneas dividem a mesma transação: o commit de uma confirma escritas incompletas da outra. A primeira chamada também tem corrida na inicialização.
Recommendation: Abrir uma conexão por requisição, com fechamento no teardown, e mover schema e seed para uma inicialização explícita (T08).

### [HIGH] Multi-step Operation Without Transaction (AP-09)
File: models.py:133-169
File: app.py:47-57
Description: criar_pedido verifica o estoque, insere o pedido, insere os itens e baixa o estoque em passos soltos, com commit só no fim e sem rollback em caso de erro. A baixa (163-166) não confere de novo se há saldo. O reset do banco faz quatro DELETE do mesmo jeito.
Impact: Duas compras simultâneas do último item passam na verificação e deixam o estoque negativo. Se um passo falhar depois do INSERT do pedido, a escrita parcial fica pendente na conexão global e é confirmada pelo commit da próxima requisição.
Recommendation: Envolver tudo em uma transação com rollback e baixar o estoque com UPDATE condicional (estoque >= quantidade), conferindo rowcount (T09).

### [HIGH] Insecure Configuration Hardcoded (AP-10)
File: app.py:8-9, 88
File: database.py:5
Description: DEBUG = True e debug=True fixos, host 0.0.0.0, porta 5000 e caminho do banco literais, e CORS(app) sem restrição de origem.
Impact: O depurador do Werkzeug fica acessível pela rede, com traceback e console protegido apenas por PIN, e qualquer site pode chamar a API pelo navegador do usuário.
Recommendation: Ler debug, host, porta, banco e origens de CORS do ambiente, com padrões seguros: debug desligado e host 127.0.0.1 (T02).

### [HIGH] Missing or Fake Authorization (AP-11)
File: controllers.py:167-186
File: app.py:11-26
Description: O login devolve os dados do usuário sem emitir token nem sessão, e nenhuma rota verifica quem está chamando. O campo "tipo" (admin ou cliente) existe no banco, mas não é usado em nenhuma decisão. O cadastro não aceita "tipo" do corpo, então não há escalada de privilégio por esse caminho.
Impact: Qualquer cliente anônimo cria, altera e apaga produtos, muda o status de qualquer pedido e lê os pedidos de qualquer usuário. O usuario_id do pedido é escolhido por quem chama.
Recommendation: Proteger já as rotas administrativas (T05). A autenticação completa das demais rotas muda o contrato e é decisão de produto: registrar como pendência.

### [HIGH] Tight Coupling Without Dependency Injection (AP-12)
File: models.py:1, 5, 25, 44, 55, 66, 73, 90, 106, 123, 134, 172, 204, 236, 276, 286
File: controllers.py:2-3, 266
File: app.py:3-4, 49, 66, 82
Description: Todas as funções de dados chamam get_db(), acessor global importado do módulo database, e os handlers importam models diretamente. O caminho do banco não pode ser trocado por parâmetro.
Impact: Não é possível testar uma função com banco temporário ou em memória sem alterar variáveis do módulo.
Recommendation: Models recebem o provedor de conexão e controllers recebem os models pelo construtor, montados em create_app() (T08).

### [HIGH] Missing Input Validation (AP-14)
File: models.py:139-146, 163-166
File: controllers.py:195-203
Description: A quantidade dos itens do pedido não é validada. Um valor negativo passa na checagem "estoque < quantidade", gera total negativo e aumenta o estoque na baixa. O mesmo produto repetido em dois itens é checado isoladamente contra o estoque cheio. Também não se verifica se usuario_id existe. Severidade elevada de MEDIUM para HIGH porque a falha permite fraude e corrompe dados.
Impact: Um pedido com quantidade -5 cria crédito, reduz o faturamento do relatório e infla o estoque. Dois itens do mesmo produto podem vender mais do que há em estoque.
Recommendation: Exigir quantidade inteira positiva, produto_id inteiro e usuário existente, e somar quantidades por produto antes de checar o estoque (T11).

### [MEDIUM] N+1 Queries (AP-13)
File: models.py:139-140, 154-155, 187-199, 219-231, 239-254
Description: As duas listagens de pedidos fazem uma consulta de itens por pedido e uma consulta de produto por item. A criação de pedido consulta cada produto duas vezes. O relatório faz cinco consultas onde caberia uma agregação.
Impact: Listar 100 pedidos com 3 itens cada custa 401 consultas, e o tempo cresce com o volume de dados.
Recommendation: Usar JOIN para itens e nomes de produto, e uma única consulta agregada no relatório (T10).

### [MEDIUM] Missing Input Validation (AP-14)
File: controllers.py:43-50, 81-90, 118-121, 153-158, 169-171, 239-240
File: app.py:61-62
Description: Preço, estoque e nome são comparados sem checar o tipo. O PUT de produto não valida tamanho do nome nem categoria, que o POST valida. preco_min e preco_max passam por float() sem tratamento. O cadastro não valida formato nem duplicidade de e-mail. login, status e /admin/query chamam dados.get() sem checar se o corpo é nulo.
Impact: Entradas inválidas do cliente viram erro 500 em vez de 400 (preço "abc", preco_min=abc, corpo null). O PUT grava categoria inexistente, e dois usuários podem ter o mesmo e-mail.
Recommendation: Centralizar validadores de tipo, faixa e formato no controller, usados igualmente por POST e PUT, respondendo 400 (T11).

### [MEDIUM] Scattered or Swallowed Error Handling (AP-15)
File: controllers.py:10-12, 21-22, 60-62, 95-96, 108-109, 125-126, 133-134, 143-144, 164-165, 185-186, 218-220, 226-227, 234-235, 254-255, 261-262, 291-292
File: app.py:77-78
Description: O mesmo try/except Exception que devolve str(e) com status 500 aparece em 17 blocos, e não há nenhum errorhandler registrado. O except genérico também captura os erros HTTP do Flask lançados por request.get_json().
Impact: Mensagens internas do SQLite chegam ao cliente e ajudam a explorar a injeção de SQL. Um JSON malformado, que seria 400, vira 500. A maioria dos erros não deixa registro no servidor.
Recommendation: Criar erros de domínio e handlers centrais, com log da causa no servidor e mensagem genérica para o cliente (T12).

### [MEDIUM] Duplicated Code (AP-16)
File: models.py:12-21, 31-40, 304-313
File: models.py:79-86, 95-102
File: models.py:171-201, 203-233
File: controllers.py:28-46, 72-90
Description: O dicionário de produto é montado três vezes, e o de usuário, duas. As listagens de pedidos são iguais, exceto pelo filtro de usuário. A validação de produto está copiada no POST e no PUT.
Impact: Correções precisam ser repetidas em cada cópia. A validação já divergiu: o PUT não confere tamanho do nome nem categoria.
Recommendation: Um serializador por entidade, uma função de listagem com filtro opcional e um validador de produto compartilhado (T07).

### [MEDIUM] Inconsistent State / False Success (AP-18)
File: controllers.py:208-210, 245-252
File: models.py:65-70, 275-283
File: database.py:56-83
Description: Cancelar um pedido apenas imprime "Devolver estoque", sem devolver. Mudar o status de um pedido inexistente responde 200 "Status atualizado", porque rowcount não é conferido. Apagar produto já vendido deixa itens órfãos, exibidos como "Desconhecido". Os prints "ENVIANDO EMAIL/SMS/PUSH" não enviam nada. O seed de usuários depende só de a tabela de produtos estar vazia.
Impact: O estoque fica menor que o real a cada cancelamento, e o cliente da API recebe sucesso sem efeito. Se todos os produtos forem apagados, o próximo início da aplicação duplica os usuários de exemplo, inclusive o administrador.
Recommendation: Devolver o estoque na mesma transação do cancelamento, uma única vez, responder 404 para pedido inexistente, tratar a exclusão de produto com itens e separar o seed por tabela (T09).

### [MEDIUM] Inconsistent Response Contract (AP-19)
File: controllers.py:12, 20, 70, 142, 183, 206, 292
File: app.py:6, 61-64, 78
Description: Alguns erros trazem "sucesso": false (20, 183, 206) e outros não (12, 70, 142). O health usa outro formato ("status"/"detalhes"). Erros 404 de rota e 405 saem na página HTML padrão do Flask, por falta de handler na aplicação criada em app.py:6, assim como o corpo inválido em /admin/query.
Impact: O cliente precisa tratar vários formatos de erro e pode falhar ao interpretar HTML como JSON.
Recommendation: Padronizar os erros em {"erro": mensagem, "sucesso": false} nos handlers centrais (T12).

### [LOW] Print/Console Logging (AP-21)
File: app.py:56, 83-86
File: controllers.py:8, 11, 57, 61, 106, 161, 179, 182, 208-210, 219, 248, 250
Description: Toda a saída operacional usa print(), sem nível, data ou origem. As linhas 161, 179 e 182 registram o e-mail do usuário.
Impact: Não há como filtrar por gravidade nem direcionar os logs, e dados pessoais vão para a saída padrão.
Recommendation: Usar logging com níveis e registrar o id do usuário em vez do e-mail (T15).

### [LOW] Magic Numbers and Strings (AP-22)
File: models.py:150, 247, 250, 253, 257-262
File: controllers.py:47-52, 242, 247, 249, 285
File: app.py:36
Description: Faixas e percentuais de desconto (10000/5000/1000 e 10%/5%/2%), limites de nome, categorias, status de pedido e a versão "1.0.0" aparecem como literais, alguns repetidos.
Impact: Mudar uma regra exige procurar literais em vários arquivos, com risco de esquecer um.
Recommendation: Criar constantes nomeadas para status, categorias, limites, faixas de desconto e versão (T16).

### [LOW] Unused Imports and Dead Code (AP-23)
File: database.py:2
File: models.py:2
Description: "import os" em database.py e "import sqlite3" em models.py não são usados em nenhum ponto desses arquivos.
Impact: Ruído na leitura e dependência aparente que não existe.
Recommendation: Remover os imports na reorganização dos módulos (T16).

### [LOW] Poor Naming (AP-24)
File: models.py:24, 54, 65, 89, 187, 191, 219, 223
File: controllers.py:14, 56, 64, 98, 136, 160
Description: O nome "id" sobrepõe a função nativa em parâmetros e variáveis, e cursor2/cursor3 não dizem o que percorrem.
Impact: Dificulta a leitura e abre espaço para erro ao usar a função nativa id.
Recommendation: Usar produto_id e usuario_id e eliminar os cursores numerados. Os campos JSON da API não mudam (T16).

## Deprecated APIs
None detected. Versões conferidas: Python 3.12.0 (instalado nesta máquina), Flask 3.1.1 e flask-cors 5.0.1 (fixados em requirements.txt). O projeto não tem lockfile. A detecção foi estática, pela tabela do AP-17; a conferência em execução, com avisos ligados, acontece na Fase 3.

================================
Total: 25 findings
================================
```
