# Auditoria de arquitetura

Projeto: code-smells-project | Escopo: ./code-smells-project
Stack: Python + Flask 3.1.1 (declarado em requirements.txt) + flask-cors 5.0.1
Domínio: API de e-commerce (produtos, usuários/login, pedidos, relatório de vendas)
Persistência: SQLite via sqlite3 (loja.db), 4 tabelas: produtos, usuarios, pedidos, itens_pedido
Arquivos examinados: 4 (.py) | ~780 linhas (app.py 88, controllers.py 292, database.py 86, models.py 314)
Exclusões: .git, loja.db, a própria skill
Testes existentes: nenhum

Arquitetura atual: monólito plano em 4 módulos, sem pastas por camada. `app.py` registra 16 rotas, define 3 rotas inline (`/`, `/admin/reset-db`, `/admin/query`) e acessa o banco diretamente. `controllers.py` mistura HTTP, validação e notificações simuladas com `print`. `models.py` mistura SQL, regras de negócio e serialização. `database.py` guarda a conexão global, o schema e o seed.

## Resumo

CRITICAL: 6 | HIGH: 4 | MEDIUM: 5 | LOW: 4 | Total: 19

## Achados

### [CRITICAL] C1 — SQL Injection
- Local: `models.py:28, 49, 58-60, 68, 92, 110, 127-128, 140, 150, 155-165, 174, 188, 192, 280, 291-297`
- Evidência: valores vindos da requisição são concatenados nas queries. `login_usuario` (`models.py:110`) e `buscar_produtos` (`models.py:291-297`) são alcançáveis sem autenticação.
- Impacto: leitura e alteração arbitrária do banco, e bypass de login.
- Recomendação: usar queries parametrizadas (`?`).

### [CRITICAL] C2 — Execução de SQL arbitrário sem autenticação
- Local: `app.py:59-80`
- Evidência: `/admin/query` executa o campo `sql` do corpo da requisição, sem autenticação.
- Impacto: controle total do banco por qualquer cliente.
- Recomendação: remover o endpoint ou restringi-lo (autenticação e autorização, ou apenas em ambiente de desenvolvimento).

### [CRITICAL] C3 — Endpoint destrutivo sem controle de acesso
- Local: `app.py:47-57`
- Evidência: `POST /admin/reset-db` apaga as quatro tabelas sem autenticação.
- Impacto: perda total de dados por uma única requisição.
- Recomendação: proteger com autorização de admin ou removê-lo em produção.

### [CRITICAL] C4 — Segredo hardcoded e exposto em resposta
- Local: `app.py:7`, `controllers.py:289`
- Evidência: `SECRET_KEY` literal no código. `/health` devolve esse valor, além de `debug` e `db_path`. Valor omitido deste relatório.
- Impacto: vazamento de segredo para qualquer cliente. A chave deve ser considerada comprometida e rotacionada.
- Recomendação: carregar de variável de ambiente, nunca retorná-la, e remover os campos sensíveis do `/health`.

### [CRITICAL] C5 — Senhas em texto puro e expostas na API
- Local: `models.py:83, 99, 110, 127-128`, `database.py:76-78`
- Evidência: senhas gravadas e comparadas em texto puro. `GET /usuarios` e `GET /usuarios/<id>` retornam o campo `senha`.
- Impacto: vazamento direto de credenciais.
- Recomendação: usar hash com salt e nunca serializar a senha.

### [CRITICAL] C6 — Debugger do Werkzeug exposto na rede
- Local: `app.py:8, 88`
- Evidência: `debug=True` com `host="0.0.0.0"`.
- Impacto: console interativo acessível na rede, o que permite execução remota de código.
- Recomendação: controlar debug por configuração, com padrão desligado, e fazer bind em `127.0.0.1` em desenvolvimento.

### [HIGH] H1 — God module: persistência, regra de negócio e serialização no mesmo arquivo
- Local: `models.py:1-314`
- Evidência: 4 domínios no mesmo arquivo. Há regras de estoque e total (`139-147`) e desconto do relatório (`257-262`) junto com o SQL.
- Impacto: impossível testar a regra isoladamente, e qualquer mudança afeta tudo.
- Recomendação: separar em models/repositórios por domínio e extrair as regras para controllers ou serviços.

### [HIGH] H2 — Acesso a banco na camada de rotas e de controllers
- Local: `app.py:47-80`, `controllers.py:263-292`
- Evidência: handlers inline e `health_check` chamam `get_db()` e executam SQL diretamente.
- Impacto: viola a separação de camadas. Rotas e controllers dependem do detalhe de persistência.
- Recomendação: mover as rotas para uma camada de views/routes e o acesso a dados para models.

### [HIGH] H3 — Conexão global mutável compartilhada
- Local: `database.py:3-10`
- Evidência: `db_connection` global, aberta com `check_same_thread=False`, e o schema e o seed rodam dentro de `get_db()`.
- Impacto: estado compartilhado entre requisições concorrentes e acoplamento forte.
- Recomendação: conexão por requisição (ou pool) e inicialização do schema separada.

### [HIGH] H4 — Criação de pedido não atômica
- Local: `models.py:133-169`
- Evidência: verificação de estoque e baixa estão separadas, sem transação ou rollback explícito, sobre a conexão compartilhada.
- Impacto: possível superestoque (race) e estado parcial em caso de exceção.
- Recomendação: executar numa única transação, com `BEGIN`/`rollback` e validação de estoque atômica.

### [MEDIUM] M1 — Consultas N+1
- Local: `models.py:185-199, 217-231`
- Evidência: para cada pedido há uma consulta de itens, e para cada item uma consulta de produto.
- Impacto: o número de queries cresce com os dados.
- Recomendação: usar `JOIN` ou carga em lote.

### [MEDIUM] M2 — Código duplicado
- Local: `models.py:4-22, 24-41, 72-120, 171-233, 308-314`, `controllers.py:24-50 e 64-90`
- Evidência: serialização de produto e usuário repetida. `get_pedidos_usuario` e `get_todos_pedidos` são quase idênticos. Validação duplicada entre criar e atualizar produto.
- Impacto: as cópias já divergem: a atualização não valida tamanho do nome nem categoria.
- Recomendação: extrair serializadores e validações compartilhadas.

### [MEDIUM] M3 — Validação de entrada ausente ou frágil
- Local: `controllers.py:35-40, 168-169, 239-240`, `models.py:141-145`
- Evidência: `preco < 0` com valor não numérico gera erro 500. `login` e `atualizar_status_pedido` assumem corpo JSON presente. Quantidade e `usuario_id` do pedido não são validados.
- Impacto: erros 500 e pedidos com quantidade inválida.
- Recomendação: validar tipo e faixa antes da regra de negócio.

### [MEDIUM] M4 — Tratamento de erros repetido e vazamento de detalhes internos
- Local: `controllers.py:12, 20, 62, 96, 109, 125, 134, 144, 165, 187, 221, 227, 235, 255, 262, 292`
- Evidência: `try/except` em cada handler, devolvendo `str(e)` ao cliente.
- Impacto: exposição de detalhes internos e respostas de erro inconsistentes.
- Recomendação: um error handler central, que registra o erro e devolve mensagem genérica.

### [MEDIUM] M5 — Configuração hardcoded e dispersa
- Local: `app.py:88`, `database.py:5`, `controllers.py:284-288`
- Evidência: host, porta, `db_path`, versão e ambiente fixos no código. O `/health` informa `"ambiente": "producao"` com `debug: True`.
- Impacto: não é possível configurar por ambiente.
- Recomendação: módulo de configuração com variáveis de ambiente.

### [LOW] L1 — Números e listas mágicas
- Local: `models.py:257-262`, `controllers.py:50, 52, 242`
- Evidência: faixas e percentuais de desconto, limites de tamanho de nome, lista de categorias e de status inline.
- Recomendação: constantes nomeadas.

### [LOW] L2 — `print` como logging e notificações simuladas
- Local: `controllers.py:8, 11, 57, 61, 106, 161, 179, 182, 208-210, 219, 248-250`, `app.py:56, 83-86`
- Evidência: `print` no lugar de logging. A mensagem "Devolver estoque" (`controllers.py:250`) não executa nenhuma ação.
- Recomendação: usar `logging` e isolar notificações em um serviço.

### [LOW] L3 — Nomenclatura
- Local: `models.py:24, 54, 65, 89`, `controllers.py:14, 64, 98, 136`, `models.py:187-191, 219-223`
- Evidência: parâmetro `id` sobrescreve o builtin, `cursor2` e `cursor3` pouco descritivos, mistura de português e inglês.
- Recomendação: nomes descritivos e padrão único de idioma.

### [LOW] L4 — Imports sem uso
- Local: `models.py:2`, `database.py:2`
- Evidência: `sqlite3` e `os` importados e não usados.
- Recomendação: remover.

## Cobertura e limitações

- **APIs obsoletas:** nenhum uso obsoleto confirmado no código-fonte para Flask 3.1.1. A documentação oficial das versões instaladas não foi consultada.
- **Autenticação:** o projeto não tem autenticação além do login, que não emite token.
- **Execução:** a auditoria foi feita somente por leitura estática; a aplicação não foi iniciada nesta fase.

## Plano e validação

1. Criar a baseline: testes de caracterização com banco temporário e dados fictícios.
2. Adotar a estrutura MVC: `config/`, `models/`, `views/` (rotas), `controllers/`, `middlewares/error_handler.py` e `app.py` como composition root.
3. Corrigir C1 a C6, usando banco temporário nos testes.
4. Aplicar H3 e H4, depois M1 a M5 e os itens LOW.
5. Revalidar o boot e todos os endpoints.

Mudanças de contrato propostas (aprovadas pelo usuário): remover `senha` das respostas e aplicar hash nas senhas; remover ou proteger `/admin/query` e `/admin/reset-db`; remover `secret_key`, `debug` e `db_path` do `/health`; trocar o texto dos erros 500 por mensagem genérica.

---

# Estado após a Fase 3

Validação executada em ambiente isolado (venv temporário fora do repositório, Flask 3.1.1 e flask-cors 5.0.1, servidor em 127.0.0.1 com banco temporário e dados fictícios).

- Suíte `python -m unittest discover -s tests -t .`: 24 testes, todos aprovados (inclui 5 testes HTTP com o test client).
- Comparação dos models antigos e novos (14 verificações de dados): resultados idênticos.
- Servidor iniciado com `python app.py` (debug desligado, sem Traceback no log) e 24 requisições reais aos 16 endpoints originais, todas com o status esperado.

| ID | Estado | Evidência |
|---|---|---|
| C1 | Corrigido | queries parametrizadas; injeção em `/produtos/busca` e `/login` retornou 0 resultados e 401 |
| C2 | Corrigido | `/admin/query` removido; requisição real retorna 404 |
| C3 | Corrigido | `/admin/reset-db` sem token retorna 403; com token correto, 200 (teste HTTP) |
| C4 | Corrigido | `SECRET_KEY` por ambiente; `/health` sem `secret_key`, `debug`, `db_path` (verificado no servidor real) |
| C5 | Corrigido | hash PBKDF2; `/usuarios` sem `senha`; senha legada migrada no login (teste) |
| C6 | Corrigido | debug desligado por padrão (`Debug mode: off`), bind em 127.0.0.1 |
| H1 | Corrigido | models por domínio; regras nos controllers |
| H2 | Corrigido | rotas em `views/`; controllers sem SQL |
| H3 | Corrigido | `Database` abre conexão por operação; sem estado global |
| H4 | Corrigido | `BEGIN IMMEDIATE` + rollback; pedido com erro não grava nada (teste) |
| M1 | Corrigido | 2 queries por listagem (pedidos + itens com JOIN) |
| M2 | Corrigido | validação de produto única; carga de itens compartilhada |
| M3 | Corrigido | tipos e faixas validados; corpo não JSON retorna 400 (verificado no servidor real) |
| M4 | Parcial | handler central implementado; o ramo de erro 500 inesperado não foi exercitado por uma falha real |
| M5 | Corrigido | `config/settings.py` com variáveis de ambiente |
| L1 | Corrigido | constantes `FAIXAS_DESCONTO`, `CATEGORIAS_VALIDAS`, `STATUS_VALIDOS`, `NOME_MIN/NOME_MAX` |
| L2 | Parcial | `print` trocado por `logging`; a devolução de estoque no cancelamento continua não implementada (comportamento original) |
| L3 | Parcial | nomes internos renomeados; parâmetros `id` nas rotas mantidos |
| L4 | Corrigido | módulos antigos removidos; novos sem imports não usados (`compileall`) |

Mudanças de contrato aplicadas (aprovadas): senhas com hash; `senha` fora das respostas; `/admin/query` removido; `/admin/reset-db` exige `X-Admin-Token`; `/health` sem dados sensíveis; erro 500 genérico; 400 em vez de 500 para corpo/tipos inválidos; validação de produto unificada; pedido valida usuário existente e quantidades positivas.
