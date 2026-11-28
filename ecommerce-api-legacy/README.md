# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
npm install
ADMIN_TOKEN=um-token-forte npm start
```

A aplicação sobe em `http://localhost:3000`. O banco SQLite é em memória e já carrega seeds automaticamente no boot.

Exemplos de requisições estão em `api.http`.

## Estrutura (MVC)

```
src/app.js                  # composition root (createApp) e entry point
src/config/settings.js      # configuração via variáveis de ambiente
src/models/                 # acesso a dados, transações e regras de persistência
src/services/               # gateway de pagamento (simulado)
src/controllers/            # fluxo de cada caso de uso (sem dependência do Express)
src/views/routes.js         # rotas HTTP e serialização JSON
src/middlewares/            # autenticação admin e tratamento central de erros
tests/                      # testes de API (node:test)
```

## Configuração

| Variável | Padrão | Uso |
|---|---|---|
| `PORT` | `3000` | porta de escuta |
| `HOST` | `127.0.0.1` | endereço de escuta |
| `DB_PATH` | `:memory:` | arquivo SQLite (em memória por padrão) |
| `ADMIN_TOKEN` | vazio (desabilita) | token do header `X-Admin-Token` para os endpoints `/api/admin/*` e `DELETE /api/users/:id` |

As chaves antes embutidas no código (banco, gateway de pagamento) foram removidas; chaves expostas no histórico do repositório devem ser rotacionadas.

## Mudanças de contrato da refatoração

- `GET /api/admin/financial-report` e `DELETE /api/users/:id` exigem `X-Admin-Token` (403 sem token ou com `ADMIN_TOKEN` não configurado).
- Senhas são guardadas com `scrypt` e salt; a senha padrão `"123456"` foi removida e `pwd` passou a ser obrigatório para usuário novo.
- Cartão recusado não cria mais o usuário. O cartão completo e a chave do gateway não são mais registrados em log.
- Exclusão de usuário remove matrículas e pagamentos na mesma transação e responde 404 quando o usuário não existe.
- Respostas de erro agora são JSON (`{"erro": "..."}`); a entrada é validada (e-mail, cartão com 12 a 19 dígitos, `c_id` inteiro).
- O relatório financeiro tem ordem estável (por curso).

## Testes

```bash
npm test
```
