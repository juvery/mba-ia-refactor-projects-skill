# Template do relatório de auditoria (Fase 2)

O relatório é a saída da Fase 2. Ele é impresso no terminal na Fase 2 e, só depois de o usuário responder `y`, gravado em arquivo com o mesmo conteúdo. Rótulos e cabeçalhos ficam em inglês; descrições, impactos e recomendações, em português.

## Regras de preenchimento

1. **Um finding por anti-pattern e por contexto.**
   - Várias ocorrências do mesmo anti-pattern com o mesmo impacto formam um finding só, com todas as linhas em `File:`.
   - Se o mesmo anti-pattern tiver impactos diferentes em lugares diferentes, separe. Exemplo: segredo fixo no código e segredo devolvido por um endpoint.
2. **Arquivo e linhas exatos.**
   - O formato é `caminho/relativo.ext:linha`, `caminho:inicio-fim` ou uma lista (`arquivo.py:12, 40-42, 97-99`).
   - Antes de escrever, confirme cada número com `Read` ou `Grep -n`. Nunca estime.
   - Se o finding envolve mais de um arquivo, use uma linha `File:` por arquivo.
3. **Ordem:**
   - por severidade: todos os CRITICAL, depois HIGH, MEDIUM e LOW;
   - dentro da mesma severidade, pela ordem de ID do catálogo.
4. **Título:** `### [SEVERIDADE] <Nome no relatório> (<ID>)`, com o nome e o ID do `anti-patterns-catalog.md`.
5. **Campos obrigatórios:** `File`, `Description` (o que foi encontrado, com o trecho ou o valor relevante), `Impact` (consequência concreta) e `Recommendation` (o que fazer, com a transformação do playbook entre parênteses).
6. **Evidência:** só entram problemas com evidência no código lido. Não invente findings para atingir um número.
7. **APIs obsoletas:** a seção `## Deprecated APIs` é obrigatória.
   - Liste cada AP-17 com a API e o equivalente moderno.
   - Se não houver nenhuma, escreva `None detected`, informe as versões conferidas e diga que a detecção foi estática. A conferência em execução acontece na Fase 3.
8. **Totais:** `Summary` e `Total` precisam bater com a contagem de findings.

## Formato

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: <nome da pasta do projeto>
Stack:   <Linguagem> + <Framework> <versão>
Files:   <N> analyzed | ~<linhas> lines of code
Date:    <AAAA-MM-DD>

## Summary
CRITICAL: <n> | HIGH: <n> | MEDIUM: <n> | LOW: <n>

## Findings

### [CRITICAL] <Nome no relatório> (<AP-xx>)
File: <arquivo>:<linhas>
Description: <o que foi encontrado, em português>
Impact: <consequência concreta>
Recommendation: <correção> (<Txx>)

### [HIGH] ...

### [MEDIUM] ...

### [LOW] ...

## Deprecated APIs
- <arquivo>:<linhas> — <API obsoleta> → <equivalente moderno> (<AP-17>)

================================
Total: <N> findings
================================
```

## Exemplo de finding bem preenchido

```
### [CRITICAL] SQL Injection (AP-01)
File: repositorio.py:31, 58-60
Description: As consultas de busca e de login concatenam valores recebidos na requisição ("... WHERE email = '" + email + "'").
Impact: Um e-mail como "' OR '1'='1' --" autentica sem senha; qualquer filtro permite ler ou alterar tabelas.
Recommendation: Usar consultas parametrizadas com placeholders e passar os valores separados (T01).
```

## Arquivo gravado

- **Quando:** só depois de o usuário responder `y`, como primeira escrita da Fase 3. Na Fase 2 o relatório é apenas impresso. Se a resposta for `n`, nada é gravado.
- **Destino:** pasta `reports/` na raiz do repositório git. Se o projeto não estiver num repositório git, a pasta fica dentro do projeto.
- **Nome:** `audit-project-<N>.md`, com `<N>` igual ao maior número existente + 1. Se não houver nenhum, use 1.
  - **Nunca sobrescreva** um relatório existente, nem o do mesmo projeto: ele pode ser a única auditoria do código original. Se já existir um com a mesma linha `Project:`, mantenha-o e avise no terminal: `Previous report kept: <arquivo>`.
- **Conteúdo:** o bloco do relatório, de `ARCHITECTURE AUDIT REPORT` até `Total`, dentro de um bloco de código Markdown, precedido de um título `# Audit Report — <projeto>`.
- **Pergunta e caminho:** nenhum dos dois vai para o arquivo. No fim da Fase 2 o terminal mostra só a pergunta:

```
Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

  Depois do `y`, ao gravar:

```
Report saved to: <caminho do arquivo>
```
