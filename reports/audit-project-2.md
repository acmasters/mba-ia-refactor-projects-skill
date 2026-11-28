# Auditoria de arquitetura

Projeto: ecommerce-api-legacy | Escopo: ./ecommerce-api-legacy
Stack: JavaScript (Node.js) + Express ^4.18.2 + sqlite3 ^5.1.6 (declarados em package.json)
Domínio: LMS com fluxo de checkout (cursos, matrículas, pagamentos, relatório financeiro)
Persistência: SQLite em memória (`:memory:`), 5 tabelas: users, courses, enrollments, payments, audit_logs
Arquivos examinados: 3 (.js) | 180 linhas (AppManager.js 141, app.js 14, utils.js 25), mais api.http (31)
Exclusões: .git, node_modules, package-lock.json, a própria skill
Testes existentes: nenhum

Arquitetura atual: monólito em 3 arquivos. `app.js` só compõe e sobe o servidor. A classe `AppManager` cria o banco, o schema e o seed, registra as rotas e implementa checkout, relatório e exclusão com SQL e callbacks aninhados. `utils.js` mistura configuração com segredos, cache global e uma função de "criptografia". 3 endpoints: `POST /api/checkout`, `GET /api/admin/financial-report`, `DELETE /api/users/:id`.

## Resumo

CRITICAL: 5 | HIGH: 5 | MEDIUM: 4 | LOW: 4 | Total: 18

## Achados

### [CRITICAL] C1 — Credenciais e chave de pagamento hardcoded
- Local: `src/utils.js:2-4`
- Evidência: senha de banco e chave de gateway com prefixo `pk_live_` literais em `config`. Valores omitidos deste relatório.
- Impacto: vazamento de segredos via repositório. As chaves devem ser consideradas comprometidas e rotacionadas.
- Recomendação: carregar de variáveis de ambiente, sem fallback com segredo.

### [CRITICAL] C2 — Número do cartão e chave do gateway escritos em log
- Local: `src/AppManager.js:45`
- Evidência: `console.log` imprime o cartão completo e a `paymentGatewayKey` a cada checkout (confirmado no log do servidor original durante a baseline).
- Impacto: exposição de dado de cartão e de segredo em logs.
- Recomendação: nunca registrar PAN nem chave. Se necessário, registrar só os últimos 4 dígitos.

### [CRITICAL] C3 — "Hash" de senha quebrado e senha padrão
- Local: `src/utils.js:17-23`, `src/AppManager.js:68, 18`
- Evidência: `badCrypto` repete os 2 primeiros caracteres do base64 da senha. Testado isoladamente: `senhaforte`, `senhaXXXXXX` e `senha-outra` geram o mesmo resultado, e `abc123` e `abZZZZ` também. Usuário novo sem senha recebe `"123456"`. O seed grava `'123'` em texto puro.
- Impacto: qualquer senha com os mesmos 2 primeiros caracteres autentica igual; as 10.000 iterações apenas bloqueiam o event loop.
- Recomendação: hash com salt e custo (`crypto.scrypt`), sem senha padrão.

### [CRITICAL] C4 — Endpoints administrativos sem autenticação
- Local: `src/AppManager.js:80, 131-136`
- Evidência: `GET /api/admin/financial-report` expõe nomes, valores e receita. `DELETE /api/users/:id` apaga qualquer usuário. Nenhum dos dois exige autenticação.
- Impacto: vazamento de dados pessoais e financeiros e exclusão arbitrária de usuários.
- Recomendação: exigir autenticação e autorização de admin.

### [CRITICAL] C5 — God class: schema, seed, rotas, SQL, pagamento e regras num único arquivo
- Local: `src/AppManager.js:4-141`
- Evidência: a mesma classe cria o banco (7-8), define o schema e o seed (10-23), roteia (28, 80, 131), executa SQL e decide o pagamento (46).
- Impacto: impossível testar qualquer parte isoladamente; qualquer mudança afeta tudo.
- Recomendação: separar em config, models/repositórios, controllers e rotas.

### [HIGH] H1 — Regra de negócio e "pagamento" presos no handler
- Local: `src/AppManager.js:43-48, 66-72`
- Evidência: aprovação do pagamento por `cc.startsWith("4")`, criação implícita de usuário e matrícula dentro do callback da rota.
- Impacto: regra crítica sem teste e sem ponto de substituição por um gateway real.
- Recomendação: extrair para controller/serviço com um gateway de pagamento injetável.

### [HIGH] H2 — Estado global mutável
- Local: `src/utils.js:9-15, 25`
- Evidência: `globalCache` cresce sem limite e é escrito por `logAndCache`. `totalRevenue` é exportado por valor e nunca é atualizado.
- Impacto: vazamento de memória, estado compartilhado entre requisições e dado morto.
- Recomendação: remover ou encapsular o cache, com política e limite, e injetá-lo.

### [HIGH] H3 — Checkout não atômico e com ordem incorreta
- Local: `src/AppManager.js:50-62, 66-74`
- Evidência: o usuário é criado antes de o pagamento ser validado, então um cartão recusado deixa usuário criado (confirmado na baseline). Matrícula, pagamento e auditoria são inserções sem transação, e o erro do log de auditoria (57) é ignorado.
- Impacto: dados órfãos e estado parcial em caso de falha.
- Recomendação: validar o pagamento antes de gravar e executar tudo numa transação.

### [HIGH] H4 — Exclusão de usuário deixa dados órfãos e ignora erro
- Local: `src/AppManager.js:131-136`
- Evidência: o próprio retorno admite que "matrículas e pagamentos ficaram sujos". O `err` é ignorado e a resposta é sempre sucesso, mesmo para usuário inexistente (confirmado na baseline: o relatório passou a listar "Unknown" com a receita mantida).
- Impacto: integridade referencial quebrada e relatórios inconsistentes.
- Recomendação: remover matrículas e pagamentos na mesma transação e responder 404 quando não houver usuário.

### [HIGH] H5 — Acoplamento forte, sem injeção de dependência
- Local: `src/AppManager.js:2, 5-8`
- Evidência: o construtor cria o banco e importa configuração e utilitários globais.
- Impacto: não dá para trocar o banco nem testar com um banco isolado.
- Recomendação: compor dependências no `app.js` (composition root).

### [MEDIUM] M1 — Consultas N+1 e callbacks aninhados no relatório
- Local: `src/AppManager.js:83-126`
- Evidência: por curso uma consulta de matrículas, e por matrícula duas consultas (usuário e pagamento). A ordem do resultado depende da ordem de conclusão das consultas (na baseline o curso "Docker" apareceu antes de "Clean Architecture"). Sem checagem de `err` nas linhas 93, 104 e 106, uma falha lança exceção dentro do callback.
- Impacto: desempenho ruim, ordem não determinística e queda do processo em caso de erro.
- Recomendação: uma consulta com `JOIN` e agregação em memória.

### [MEDIUM] M2 — Validação de entrada mínima
- Local: `src/AppManager.js:35`
- Evidência: só verifica presença. Não valida formato de e-mail, formato do cartão nem tipo de `c_id`.
- Impacto: dados inválidos chegam ao domínio.
- Recomendação: validar tipo e formato antes da regra de negócio.

### [MEDIUM] M3 — Tratamento de erros inconsistente e sem camada central
- Local: `src/AppManager.js:38, 41, 51, 55, 57, 70, 84, 133`, `src/app.js:1-14`
- Evidência: respostas em texto puro com mensagens diferentes. Erro de banco vira "Curso não encontrado" (38). Erros ignorados em 57 e 133. Sem middleware de erro.
- Impacto: erros mascarados e contrato inconsistente.
- Recomendação: middleware de erro central e distinção entre 404 e 500.

### [MEDIUM] M4 — Configuração hardcoded
- Local: `src/utils.js:6`, `src/AppManager.js:7`
- Evidência: porta e banco fixos no código.
- Impacto: sem configuração por ambiente.
- Recomendação: módulo de configuração com variáveis de ambiente.

### [LOW] L1 — Nomes opacos
- Local: `src/AppManager.js:29-33, 52`
- Evidência: `u`, `e`, `p`, `cid`, `cc`, `enrId`. Os nomes do payload (`usr`, `eml`, `pwd`, `c_id`) fazem parte do contrato e devem ser mantidos.
- Recomendação: nomes descritivos internamente.

### [LOW] L2 — Valores mágicos
- Local: `src/AppManager.js:46, 68`, `src/utils.js:19-22`
- Evidência: `"PAID"`/`"DENIED"`, prefixo `"4"`, `"123456"`, `10000`, `substring(0, 2)`.
- Recomendação: constantes nomeadas.

### [LOW] L3 — `console.log` como logging
- Local: `src/app.js:13`, `src/utils.js:13`, `src/AppManager.js:45`
- Recomendação: um logger simples e sem dados sensíveis.

### [LOW] L4 — Código morto
- Local: `src/AppManager.js:2`, `src/utils.js:2-3, 5, 10, 25`
- Evidência: `totalRevenue` importado e não usado; `dbUser`, `dbPass` e `smtpUser` sem uso.
- Recomendação: remover.

## Cobertura e limitações

- **APIs obsoletas:** nenhum uso obsoleto confirmado em Express 4 e sqlite3 5. A documentação das versões instaladas não foi consultada.
- **Execução:** a auditoria foi feita por leitura estática. O teste da colisão do hash (C3) foi uma execução isolada da função.
- **Fora do escopo:** o checkout para e-mail já cadastrado não autentica o comprador (qualquer pessoa pode matricular um e-mail existente). Não consta nos achados originais e não foi alterado.

## Plano e validação

1. Baseline: servidor original com sequência de 10 requisições registrada.
2. Estrutura MVC: `src/config/`, `src/models/`, `src/controllers/`, `src/views/` (rotas), `src/middlewares/`, `src/services/` e `src/app.js` como composition root.
3. Corrigir C1 a C5, depois H1 a H5, M1 a M4 e os itens LOW.
4. Revalidar o boot e os 3 endpoints.

Mudanças de contrato propostas (aprovadas pelo usuário): hash de senha com `crypto.scrypt` e remoção da senha padrão; token admin para os 2 endpoints administrativos; remoção do log de cartão e chave; exclusão de usuário com remoção das matrículas e pagamentos e 404 se não existir; erros em JSON.

---

# Estado após a Fase 3

Validação executada com `npm install` no projeto (aprovado) e servidor local em 127.0.0.1:3000 com banco em memória e dados fictícios.

- `npm test`: 10 testes de API, todos aprovados.
- Servidor iniciado com `npm start` e a mesma sequência de 10 requisições da baseline reexecutada. Os status e corpos de sucesso batem com o original (inclusive os `enrollment_id`). Divergências: corpos de erro agora em JSON, `DELETE` de usuário inexistente (200 → 404), relatório com ordem estável e sem registros órfãos após a exclusão.
- Log do servidor sem número de cartão nem chave (0 ocorrências).

| ID | Estado | Evidência |
|---|---|---|
| C1 | Corrigido | `src/utils.js` removido; sem segredos em `src/` (busca por `pk_live`, senhas e usuário do banco: 0 ocorrências) |
| C2 | Corrigido | log mostra `****4444`; teste e log do servidor real sem cartão completo nem chave |
| C3 | Corrigido | `scrypt` com salt; teste garante hashes diferentes para senhas com mesmo prefixo; senha padrão removida |
| C4 | Corrigido | sem token: 403 (testes e servidor real) |
| C5 | Corrigido | `AppManager` dividido em config, models, services, controllers, views e middlewares |
| H1 | Corrigido | `PaymentGateway` injetável; regra no `CheckoutController` |
| H2 | Corrigido | cache global e `totalRevenue` removidos (nada os lia) |
| H3 | Corrigido | pagamento decidido antes de gravar (recusado não cria usuário, testado); gravações numa transação. O rollback em falha não foi exercitado com falha injetada |
| H4 | Corrigido | exclusão em cascata numa transação; 404 para inexistente; relatório sem "Unknown" (testado) |
| H5 | Corrigido | composição em `src/app.js` (`createApp`); testes usam banco isolado |
| M1 | Corrigido | uma consulta com JOIN; ordem estável por curso (verificado no servidor real) |
| M2 | Corrigido | validação de e-mail, cartão (12 a 19 dígitos), `c_id` e senha de novo usuário |
| M3 | Parcial | handler central e JSON 400/404 verificados; o ramo 500 inesperado não foi exercitado por uma falha real |
| M4 | Corrigido | `src/config/settings.js` com `PORT`, `HOST`, `DB_PATH`, `ADMIN_TOKEN` |
| L1 | Parcial | nomes internos descritivos; `usr`, `eml`, `pwd`, `c_id` mantidos por contrato |
| L2 | Corrigido | `PAYMENT_STATUS`, `APPROVED_CARD_PREFIX`, `KEY_LENGTH`, `SALT_BYTES` |
| L3 | Corrigido | `src/utils/logger.js` e logs sem dados sensíveis |
| L4 | Corrigido | `totalRevenue`, `dbUser`, `dbPass` e `smtpUser` removidos |

Mudanças de contrato aplicadas (aprovadas): `X-Admin-Token` nos endpoints administrativos; senhas com `scrypt` e `pwd` obrigatório para usuário novo; cartão recusado não cria usuário; erros em JSON; exclusão em cascata com 404; relatório com ordem estável; servidor escuta em 127.0.0.1 por padrão.
