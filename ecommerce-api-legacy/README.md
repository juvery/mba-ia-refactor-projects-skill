# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
npm install
npm start
```

A aplicação sobe em `http://localhost:3000`. O banco SQLite é em memória e já carrega seeds automaticamente no boot.

Exemplos de requisições estão em `api.http`.

## Configuração

As variáveis de ambiente estão documentadas em `.env.example`. As rotas `GET /api/admin/financial-report` e `DELETE /api/users/:id` exigem o cabeçalho `Authorization: Bearer <ADMIN_TOKEN>`; sem `ADMIN_TOKEN` definido, respondem 401.

A exclusão de usuário anonimiza o cadastro (nome, e-mail e senha) e mantém matrículas e pagamentos, para não alterar o histórico financeiro; no relatório, o aluno aparece como "Unknown".
