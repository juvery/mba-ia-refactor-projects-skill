# code-smells-project

API de E-commerce em Python/Flask usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
pip install -r requirements.txt
python app.py
```

A aplicação sobe em `http://localhost:5000`. O banco SQLite (`loja.db`) é criado automaticamente no primeiro boot, já com produtos e usuários de exemplo.

## Configuração

Tudo é lido de variáveis de ambiente, documentadas em `.env.example`. O arquivo `.env` não é carregado sozinho: exporte as variáveis antes de iniciar.

Por padrão, o servidor escuta só em `127.0.0.1`, com debug e CORS desligados.

## Rotas administrativas

`GET /relatorios/vendas`, `POST /admin/reset-db` e `POST /admin/query` exigem o token definido em `ADMIN_TOKEN`. Sem ele, respondem 401.

```bash
ADMIN_TOKEN=meu-token python app.py
curl -H "Authorization: Bearer meu-token" http://localhost:5000/relatorios/vendas
```

## Estrutura

- `app.py`: ponto de entrada.
- `src/app.py`: monta a aplicação (`create_app`).
- `src/config/`: variáveis de ambiente e constantes de negócio.
- `src/models/`: schema, transações e acesso a dados.
- `src/controllers/`: validação e regras de negócio.
- `src/views/`: rotas (Blueprints) e respostas HTTP.
- `src/middlewares/`: token de administrador e tratamento central de erros.
- `src/services/`: notificações.
