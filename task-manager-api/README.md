# task-manager-api

API de Task Manager em Python/Flask usada como entrada do desafio `refactor-arch`. Diferente dos outros projetos, este já possui alguma separação de camadas (`models/`, `routes/`, `services/`, `utils/`), mas ainda contém problemas arquiteturais e de qualidade.

## Como rodar

```bash
pip install -r requirements.txt
python seed.py
python app.py
```

A aplicação sobe em `http://localhost:5000`. O `seed.py` popula o banco SQLite (`tasks.db`) com usuários, categorias e tasks de exemplo — **rode-o antes do primeiro boot**, caso contrário os endpoints vão retornar listas vazias.


## Configuração

A configuração vem de variáveis de ambiente ou de um arquivo `.env`; veja `.env.example`. Por padrão, a aplicação escuta só em `127.0.0.1`, com debug e CORS desligados.

Defina `ADMIN_TOKEN` para liberar as operações administrativas, que respondem 401 sem ele: excluir usuário, atribuir papel `admin` ou `manager` e alterar senha, papel ou situação de um usuário.

```bash
curl -X DELETE http://localhost:5000/users/2 -H "Authorization: Bearer $ADMIN_TOKEN"
```

## Estrutura

- `app.py`: ponto de entrada e composição da aplicação (`create_app`)
- `config/`: configuração e constantes de domínio
- `routes/`: rotas HTTP, um arquivo por recurso
- `controllers/`: validação e regras de negócio
- `models/`: entidades e acesso a dados
- `middlewares/`: tratamento de erros e token de administrador
