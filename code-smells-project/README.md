# code-smells-project

API de E-commerce em Python/Flask usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
pip install -r requirements.txt
python app.py
```

A aplicação sobe em `http://localhost:5000`. O banco SQLite (`loja.db`) é criado automaticamente no primeiro boot, já com produtos e usuários de exemplo.

## Estrutura (MVC)

```
app.py                      # composition root (create_app) e entry point
config/settings.py          # configuração via variáveis de ambiente
models/                     # acesso a dados e regras de domínio (SQLite)
controllers/                # fluxo de cada caso de uso (sem dependência do Flask)
views/routes.py             # rotas HTTP e serialização JSON
middlewares/error_handler.py# tratamento centralizado de erros
tests/                      # testes de caracterização
```

## Configuração

| Variável | Padrão | Uso |
|---|---|---|
| `SECRET_KEY` | aleatória por processo | chave do Flask |
| `FLASK_DEBUG` | desligado | `1`/`true` ativa o debug (nunca em produção) |
| `HOST` / `PORT` | `127.0.0.1` / `5000` | endereço de escuta |
| `DB_PATH` | `loja.db` | arquivo SQLite |
| `APP_ENV` / `APP_VERSION` | `development` / `1.0.0` | exibidos em `/health` |
| `ADMIN_TOKEN` | vazio (desabilita) | token do header `X-Admin-Token` para `POST /admin/reset-db` |

## Mudanças de contrato da refatoração

- Senhas agora são armazenadas com hash (PBKDF2); senhas em texto puro de bancos antigos são migradas no primeiro login.
- `GET /usuarios` e `GET /usuarios/<id>` não retornam mais `senha`.
- `POST /admin/query` foi removido; `POST /admin/reset-db` exige `X-Admin-Token`.
- `GET /health` não expõe mais `secret_key`, `debug` nem `db_path`.
- Erros inesperados retornam `{"erro": "Erro interno do servidor"}` com status 500.
- Corpo ausente/não JSON e tipos inválidos retornam 400 (antes, 500); a validação de produto é a mesma em criação e atualização.
- Pedidos validam usuário existente e quantidades inteiras positivas.

## Testes

```bash
python -m unittest discover -s tests -t .
```

Os testes de `tests/test_http.py` exigem Flask instalado e são ignorados caso contrário.
