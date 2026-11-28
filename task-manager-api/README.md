# task-manager-api

API de Task Manager em Python/Flask usada como entrada do desafio `refactor-arch`. Diferente dos outros projetos, este já possui alguma separação de camadas (`models/`, `routes/`, `services/`, `utils/`), mas ainda contém problemas arquiteturais e de qualidade.

## Como rodar

```bash
pip install -r requirements.txt
python seed.py
python app.py
```

A aplicação sobe em `http://localhost:5000`. O `seed.py` popula o banco SQLite (`tasks.db`) com usuários, categorias e tasks de exemplo — **rode-o antes do primeiro boot**, caso contrário os endpoints vão retornar listas vazias. O seed recusa rodar em um banco que já tem dados; use `python seed.py --reset` para apagar tudo e popular de novo.

## Estrutura (MVC)

```
app.py                       # composition root (create_app) e entry point
config/settings.py           # configuração via variáveis de ambiente
models/                      # entidades (Task, User, Category) e constantes de domínio
repositories/                # acesso a dados (SQLAlchemy 2.0 `select`)
controllers/                 # validação e regras de cada caso de uso (sem dependência do Flask)
routes/                      # views: rotas HTTP e serialização JSON
middlewares/                 # autenticação por token e tratamento central de erros
services/                    # emissão de tokens e notificações por e-mail (não ligada às rotas)
utils/                       # relógio UTC e paginação
tests/                       # testes de API (unittest)
```

## Configuração

| Variável | Padrão | Uso |
|---|---|---|
| `SECRET_KEY` | aleatória por processo | assina os tokens (defina um valor fixo para que os tokens sobrevivam a reinícios) |
| `FLASK_DEBUG` | desligado | `1`/`true` ativa o debug (nunca em produção) |
| `HOST` / `PORT` | `127.0.0.1` / `5000` | endereço de escuta |
| `DATABASE_URI` | `sqlite:///tasks.db` | banco de dados |
| `TOKEN_MAX_AGE` | `86400` | validade do token, em segundos |
| `SMTP_HOST` / `SMTP_PORT` / `SMTP_USER` / `SMTP_PASSWORD` | `smtp.gmail.com` / `587` / vazio / vazio | usados apenas pelo `NotificationService` |

As credenciais antes embutidas no código foram removidas; chaves expostas no histórico do repositório devem ser rotacionadas.

## Autenticação

`POST /login` devolve um `token` assinado. Envie-o em `Authorization: Bearer <token>`. São públicos apenas `GET /`, `GET /health`, `POST /login` e `POST /users`; os demais endpoints respondem 401 sem token válido.

- Só um administrador define um `role` diferente de `user` ao criar um usuário (`POST /users`).
- Só o próprio usuário ou um administrador altera (`PUT`) ou exclui (`DELETE`) um usuário; apenas administradores alteram `role` e `active`.

## Mudanças de contrato da refatoração

- Autenticação por token assinado em quase todos os endpoints (antes, nenhum exigia credencial e o token era `fake-jwt-token-<id>`).
- O hash da senha não é mais devolvido em nenhuma resposta; as senhas agora usam hash com salt, e hashes MD5 antigos são trocados no primeiro login.
- Entradas inválidas retornam 400 (antes, `priority` não numérico e filtros numéricos inválidos causavam 500).
- Erros inesperados e rotas inexistentes respondem JSON (`{"error": "..."}`).
- A data inválida na atualização de task usa a mesma mensagem da criação (`Formato de data inválido. Use YYYY-MM-DD`).
- Cores de categoria precisam estar no formato `#RRGGBB`.
- As listagens aceitam `page` e `per_page` (máximo 100). Sem esses parâmetros, retornam todos os registros como antes.

## Testes

```bash
python -m unittest discover -s tests -t .
```
