# Análise de projeto (Fase 1)

Heurísticas para descobrir, sem executar nada, a linguagem, o framework, o banco, o domínio e a arquitetura atual de um projeto. O resultado alimenta o resumo da Fase 1, a auditoria e a escolha da estrutura-alvo.

## Sumário

1. Escopo: o que entra na análise
2. Linguagem e gerenciador de dependências
3. Framework e versão
4. Banco de dados e acesso a dados
5. Ponto de entrada, comando de execução e porta
6. Domínio da aplicação
7. Arquitetura atual
8. Contagem de arquivos e linhas
9. Formato do resumo da Fase 1

---

## 1. Escopo: o que entra na análise

A raiz da análise é o diretório em que a skill foi chamada, que é o projeto. Leia os arquivos de código-fonte da aplicação e os manifestos.

**Ignore sempre:**

- dependências instaladas: `node_modules/`, `.venv/`, `venv/`, `env/`, `site-packages/`, `vendor/`;
- artefatos: `__pycache__/`, `*.pyc`, `dist/`, `build/`, `coverage/`, `.pytest_cache/`;
- bancos e dados locais: `*.db`, `*.sqlite`, `*.sqlite3`, `instance/`;
- configuração de ferramentas e a própria skill: `.git/`, `.claude/`, `.vscode/`, `.idea/`;
- lockfiles: `package-lock.json`, `yarn.lock`, `poetry.lock`. Eles **não** contam como código, mas são lidos para versões e para dependências obsoletas (AP-17).

## 2. Linguagem e gerenciador de dependências

| Sinal (arquivo na raiz) | Linguagem | Dependências |
|---|---|---|
| `requirements.txt`, `pyproject.toml`, `Pipfile`, `setup.py` | Python | pip, Poetry ou Pipenv |
| `package.json` | JavaScript, ou TypeScript se houver `tsconfig.json` ou arquivos `.ts` | npm, yarn ou pnpm, conforme o lockfile |
| `go.mod` | Go | go modules |
| `pom.xml`, `build.gradle` | Java ou Kotlin | Maven ou Gradle |
| `composer.json` | PHP | Composer |
| `Gemfile` | Ruby | Bundler |

Sem manifesto, decida pela extensão predominante dos arquivos de código. Se houver mais de uma linguagem, informe a principal (a do ponto de entrada) e cite a outra.

## 3. Framework e versão

Procure o framework no manifesto e confirme pelo import no código.

| Framework | No manifesto | No código |
|---|---|---|
| Flask | `flask==x.y.z` | `from flask import Flask`, `Flask(__name__)`, `Blueprint(` |
| FastAPI | `fastapi` | `FastAPI(`, `APIRouter(` |
| Django | `django` | `manage.py`, `settings.py`, `urls.py` |
| Express | `"express": "^x.y.z"` | `require('express')`, `express()`, `express.Router()` |
| NestJS | `@nestjs/core` | `@Module(`, `@Controller(` |
| Fastify | `fastify` | `fastify(` |

**Versão:**

- Use a versão fixada (`==`) no `requirements.txt`.
- No Node, use a versão **resolvida** no lockfile (`"node_modules/express": { "version": ... }`). Se não houver lockfile, use a faixa do `package.json` e diga que é faixa.

**Dependências:** liste as de produção do manifesto, sem o framework e sem as transitivas.

## 4. Banco de dados e acesso a dados

| Sinal | Banco | Forma de acesso |
|---|---|---|
| `import sqlite3`, `sqlite3.connect(` | SQLite | SQL manual |
| `require('sqlite3')`, `new sqlite3.Database(` | SQLite (`':memory:'` = em memória) | SQL manual com callbacks |
| `flask_sqlalchemy`, `SQLAlchemy(`, `db.Model` | o da URI (`sqlite:///`, `postgresql://`, `mysql://`) | ORM |
| `psycopg2`, `pg`, `mysql`, `mysql2`, `pymysql` | PostgreSQL ou MySQL | SQL manual ou query builder |
| `mongoose`, `pymongo` | MongoDB | ODM ou driver |
| `prisma`, `sequelize`, `typeorm`, `knex` | o configurado | ORM ou query builder |

**Tabelas:**

- Liste os nomes que aparecem em `CREATE TABLE`.
- No ORM, use `__tablename__` ou o nome do model.
- Também valem `INSERT INTO` e `FROM`, quando não houver schema explícito.

## 5. Ponto de entrada, comando de execução e porta

- **Python:**
  - o arquivo com `if __name__ == "__main__":` e `app.run(` é o ponto de entrada;
  - o comando é `python <arquivo>`;
  - o README pode pedir passos antes, como um `seed.py`. Registre-os.
- **Node:**
  - o comando é o `scripts.start` do `package.json`; na falta dele, `node <main>`;
  - o ponto de entrada é o arquivo que chama `app.listen(`.
- **Porta:**
  - vem do argumento de `app.run(port=...)`, de `app.listen(...)` ou da configuração que ele lê;
  - registre também o host (`0.0.0.0` ou `127.0.0.1`) e se o debug está ligado. Os dois alimentam o AP-10.
- **Comando registrado:** guarde o comando de execução exatamente como está. A refatoração precisa mantê-lo funcionando (ver `mvc-guidelines.md`).

## 6. Domínio da aplicação

Deduza o domínio dos nomes de tabelas, models, rotas e campos. **Não** o deduza do nome da pasta.

- Descreva em uma linha: tipo de sistema e entidades principais, por exemplo "API de reservas de eventos (eventos, reservas, clientes)".
- Cite o fluxo de negócio principal, se houver um evidente, como pagamento, reserva ou aprovação.
- Se o README do projeto descrever o domínio, confirme pelo código; não copie.

## 7. Arquitetura atual

Classifique em uma das categorias abaixo e justifique em uma frase.

| Categoria | Sinais |
|---|---|
| **Monolítica sem camadas** | rotas, SQL e regra de negócio no mesmo arquivo ou em poucos arquivos sem papéis claros; um arquivo "manager" ou "utils" que faz tudo |
| **Camadas parciais** | pastas como `models/`, `routes/`, `services/` e `utils/` existem, mas a regra de negócio está nas rotas; services ou utils sem uso; consultas espalhadas |
| **MVC ou camadas consistente** | rotas finas que chamam controllers; acesso a dados só nos models ou repositórios; configuração isolada; tratamento de erro central |

**Mapeamento:** registre, para cada arquivo, o papel que ele cumpre hoje (rotas, acesso a dados, regra de negócio, configuração, utilidades, script). Isso dá a base do item "God Class" (AP-06) e da estrutura-alvo.

## 8. Contagem de arquivos e linhas

- **Source files:** conte os arquivos de código-fonte da aplicação (`.py`, `.js`, `.ts`, `.mjs`, `.cjs` e equivalentes), excluindo o que a seção 1 manda ignorar.
  - Scripts auxiliares do projeto, como `seed.py`, contam. `__init__.py` vazio também conta, desde que exista.
  - Liste os arquivos contados: o número precisa bater com a realidade.
- **Linhas de código:** some as linhas dos arquivos contados (`wc -l` ou contagem pelo `Read`) e informe aproximado ("~800").

## 9. Formato do resumo da Fase 1

Imprima exatamente neste formato. Os rótulos ficam em inglês e os valores, em português quando forem texto livre.

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      <linguagem e versão, se conhecida>
Framework:     <framework> <versão>
Dependencies:  <dependências de produção, separadas por vírgula>
Domain:        <domínio em uma linha>
Architecture:  <categoria> — <justificativa curta>
Source files:  <N> files analyzed
DB tables:     <tabelas, separadas por vírgula>
Database:      <banco> via <forma de acesso>
Entry point:   <arquivo> (<comando>, porta <porta>)
================================
```

Depois do bloco, liste em uma linha os arquivos contados em "Source files".
