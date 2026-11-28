# Auditoria de arquitetura

Projeto: task-manager-api | Escopo: ./task-manager-api
Stack: Python + Flask 3.0.0 + Flask-SQLAlchemy 3.1.1 + flask-cors 4.0.0 (declarados em requirements.txt)
Domínio: gerenciador de tarefas (tasks, usuários, categorias, relatórios, login)
Persistência: SQLite via SQLAlchemy (tasks.db), tabelas: users, tasks, categories
Arquivos examinados: 14 (.py) | 1.158 linhas
Exclusões: .git, tasks.db, __pycache__, a própria skill
Testes existentes: nenhum
Dependências declaradas e sem uso no código: marshmallow, requests, python-dotenv

Arquitetura atual: parcialmente em camadas (`models/`, `routes/`, `services/`, `utils/`), mas sem camada de controllers. `app.py` configura, registra 3 blueprints e executa `db.create_all()` no import. As rotas (733 linhas) validam entrada, aplicam regras, consultam o banco e serializam. `services/notification_service.py` nunca é usado e `utils/helpers.py` é quase todo código morto. 23 endpoints.

## Resumo

CRITICAL: 5 | HIGH: 2 | MEDIUM: 8 | LOW: 4 | Total: 19

> Errata (verificada na execução da Fase 3): o achado H2 é um falso positivo. Ver "Estado após a Fase 3". Contagem confirmada: 18.

## Achados

### [CRITICAL] C1 — Segredos hardcoded
- Local: `app.py:13`, `services/notification_service.py:7-10`
- Evidência: `SECRET_KEY` e credenciais SMTP (usuário e senha) literais no código. Valores omitidos deste relatório.
- Impacto: vazamento via repositório. As credenciais devem ser consideradas comprometidas e rotacionadas.
- Recomendação: carregar de variáveis de ambiente, sem fallback com segredo.

### [CRITICAL] C2 — Senhas com MD5 sem salt
- Local: `models/user.py:27-32`, `seed.py:19, 26, 33`
- Evidência: `hashlib.md5(pwd)` na gravação e na checagem. O seed usa senhas de 4 caracteres.
- Impacto: hashes quebráveis instantaneamente por tabela arco-íris ou força bruta.
- Recomendação: hash com salt e custo (`werkzeug.security`), com migração dos hashes MD5 existentes no login.

### [CRITICAL] C3 — Hash da senha exposto nas respostas da API
- Local: `models/user.py:16-25` (campo `password`), usado em `routes/user_routes.py:33, 85, 129, 209`
- Evidência: `to_dict()` devolve o hash em `GET /users/<id>`, `POST /users`, `PUT /users/<id>` e `POST /login` (confirmado na baseline).
- Impacto: vazamento de credenciais a qualquer cliente.
- Recomendação: nunca serializar o hash da senha.

### [CRITICAL] C4 — Sem autenticação nem autorização; token falso; escalada de privilégio
- Local: `routes/user_routes.py:185-211` (token `'fake-jwt-token-' + id` na linha 210), `:42-78` (role vem do corpo, linhas 52 e 71-78), `:119-122`, `:134-151`
- Evidência: nenhum endpoint exige credencial. Qualquer cliente cria um usuário `admin` (confirmado na baseline: `POST /users` anônimo com `role: admin` respondeu 201), edita o role de outro, apaga usuários (com as tasks) e altera categorias.
- Impacto: controle total dos dados e das contas por qualquer cliente.
- Recomendação: emitir token assinado, exigir autenticação e restringir ações por role, com o role inicial controlado pelo servidor.

### [CRITICAL] C5 — Debugger do Werkzeug exposto na rede
- Local: `app.py:34`
- Evidência: `debug=True` com `host='0.0.0.0'` (confirmado no boot do original: `Debug mode: on`, escutando em todas as interfaces).
- Impacto: console interativo acessível na rede, o que permite execução remota de código.
- Recomendação: debug controlado por configuração, desligado por padrão, e bind em `127.0.0.1` em desenvolvimento.

### [HIGH] H1 — Regra de negócio e persistência dentro das rotas (sem controllers)
- Local: `routes/task_routes.py:11-299`, `routes/user_routes.py:10-211`, `routes/report_routes.py:12-223`
- Evidência: criação e atualização de task (85-223), estatísticas (273-299), relatórios (12-155) e regra de atraso estão nos handlers, com `Model.query` e `db.session` direto.
- Impacto: impossível testar a regra sem HTTP, e a mesma regra é copiada em vários handlers.
- Recomendação: extrair controllers (e serviços para as regras), deixando as rotas só com a camada HTTP.

### [HIGH] H2 — Integridade referencial: categoria excluída deixa tasks órfãs
- Local: `routes/report_routes.py:211-223`, `models/task.py:14`
- Evidência: `delete_category` apaga a categoria sem tratar as tasks que a referenciam, e o SQLite não aplica chaves estrangeiras por padrão. `delete_user` (`user_routes.py:140-145`) apaga as tasks do usuário sem aviso (comportamento atual, preservado por contrato).
- Impacto: `category_id` aponta para registro inexistente e `category_name` passa a vir nulo.
- Recomendação: ao excluir a categoria, zerar `category_id` das tasks na mesma transação.
- **Errata: falso positivo.** Na baseline (`DELETE /categories/4` seguido de `GET /tasks/4`) o `category_id` veio `null`: o relacionamento `backref='tasks'` do ORM zera a chave estrangeira dos filhos ao excluir a categoria. A suposição sobre o comportamento do SQLAlchemy não foi verificada antes de reportar.

### [MEDIUM] M1 — Consultas N+1
- Local: `routes/task_routes.py:14-60` (linhas 42 e 51), `routes/user_routes.py:22`, `routes/report_routes.py:53-68, 163`
- Evidência: uma consulta de usuário e uma de categoria por task; `len(u.tasks)` por usuário; uma consulta por usuário nos relatórios e uma contagem por categoria.
- Impacto: o número de queries cresce com os dados.
- Recomendação: `joinedload`/agregações em uma consulta.

### [MEDIUM] M2 — Código duplicado
- Local: regra de atraso em `task_routes.py:30-38, 71-79, 283-287`, `user_routes.py:171-180`, `report_routes.py:34-36, 132-135` (e `Task.is_overdue` em `models/task.py:50-60`, sem uso); serialização de task em `task_routes.py:16-26` e `user_routes.py:162-169` (já existe `Task.to_dict`); validação de task em `task_routes.py:85-154` e `156-223` (e `utils/helpers.py:57-108`, sem uso); regex de e-mail em `user_routes.py:61, 106` e `helpers.py:21`.
- Impacto: as cópias divergem: a criação e a atualização usam mensagens diferentes para a mesma validação de data.
- Recomendação: uma implementação para cada regra, no model ou no controller.

### [MEDIUM] M3 — Validação de entrada ausente ou frágil (gera 500)
- Local: `task_routes.py:113, 182` (`priority` não numérico), `:261, 264` (`int()` em query string), `report_routes.py:196-202` (corpo ausente) e `:180` (cor sem validação, `is_valid_color` não é usado), `user_routes.py:103, 125`
- Evidência: tipos errados provocam `TypeError`/`ValueError` não tratados (confirmado na baseline: `priority: "alta"` e `?priority=abc` responderam 500).
- Impacto: respostas 500 e dados inválidos gravados (`active` sem checar o tipo).
- Recomendação: validar tipo e faixa antes da regra.

### [MEDIUM] M4 — Tratamento de erros por `except:` genérico, sem camada central
- Local: `task_routes.py:62, 137, 204, 236`, `user_routes.py:130, 149`, `report_routes.py:186, 207, 221`, `utils/helpers.py:46, 88`
- Evidência: `except:` sem tipo, que esconde a causa (`get_tasks` devolve "Erro interno" para qualquer falha). Não há error handler central.
- Impacto: falhas mascaradas e diagnóstico difícil.
- Recomendação: exceções tipadas e um handler central que registra o erro.

### [MEDIUM] M5 — Configuração hardcoded e app sem factory
- Local: `app.py:11, 30-31, 34`, `app.py:22-28`
- Evidência: URI do banco, porta e host fixos; `db.create_all()` executado no import do módulo; rotas `/` e `/health` inline no `app.py`.
- Impacto: sem configuração por ambiente e com efeito colateral ao importar.
- Recomendação: módulo de configuração, `create_app()` e rotas movidas para as views.

### [MEDIUM] M6 — Listagens sem paginação
- Local: `task_routes.py:14`, `:247-266`, `user_routes.py:12`, `report_routes.py:159`
- Evidência: todas as listagens retornam todos os registros (o próprio seed registra "Endpoints retornam todos os registros").
- Impacto: custo cresce com o volume.
- Recomendação: paginação opcional por `page` e `per_page`, sem mudar o padrão atual.

### [MEDIUM] M7 — APIs obsoletas
- Local: `Query.get()` em `task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227`, `user_routes.py:29, 94, 136, 155`, `report_routes.py:105, 192, 213`; `datetime.utcnow()` em `models/task.py:15-16, 52`, `models/category.py:11`, `models/user.py:14`, `task_routes.py`, `user_routes.py`, `report_routes.py`, `utils/helpers.py:38`, `services/notification_service.py:35`, `seed.py`
- Evidência (confirmada na documentação): `Query.get()` é legado no SQLAlchemy 2.0, e o substituto é `db.session.get(Model, id)`; `datetime.utcnow()` está obsoleto desde o Python 3.12, e o substituto é `datetime.now(timezone.utc)`. O ambiente de validação resolveu SQLAlchemy 2.1.9 e o seed original emitiu `DeprecationWarning` para `utcnow()`.
- Impacto: avisos hoje e remoção futura.
- Recomendação: migrar para os equivalentes, cuidando para manter datetimes sem fuso nas colunas atuais.

### [MEDIUM] M8 — Seed destrutivo sem proteção
- Local: `seed.py:11-14`
- Evidência: `python seed.py` apaga todas as tabelas antes de popular, sem confirmação.
- Impacto: perda de dados se executado contra um banco em uso.
- Recomendação: recusar se já houver dados, a menos que se peça o reset explicitamente.

### [LOW] L1 — Nomes pouco descritivos
- Local: `report_routes.py:24-28` (`p1`..`p5`), `task_routes.py` (`t`, `cat`), `seed.py:78` (`td`), `models/category.py:14` (`d`)
- Recomendação: nomes descritivos.

### [LOW] L2 — Valores mágicos
- Local: listas de status em `task_routes.py:110-112, 177`; prioridade 1-5 em `:113, 182`; título 3-200 em `:94-98`; senha mínima 4 em `user_routes.py:64, 115`; 7 dias em `report_routes.py:45` (constantes já existem em `helpers.py:110-116`, sem uso)
- Recomendação: constantes nomeadas e únicas.

### [LOW] L3 — `print` como logging
- Local: `task_routes.py:149, 153, 219, 234`, `user_routes.py:83, 89, 147`, `helpers.py:36-41`, `notification_service.py:21, 24`
- Recomendação: usar `logging`.

### [LOW] L4 — Código morto e imports sem uso
- Local: `app.py:7`, `task_routes.py:7`, `user_routes.py:6`, `report_routes.py:7-8`, `utils/helpers.py:3-7, 9-55`, `models/task.py:3`, `services/notification_service.py:1-48` (nunca instanciado), `requirements.txt:4-6`
- Evidência: busca por usos no projeto: `NotificationService` e as funções de `helpers.py` não são chamadas; `marshmallow`, `requests` e `python-dotenv` não são importados.
- Recomendação: remover.

## Cobertura e limitações

- **Execução:** a auditoria foi estática. A validação foi feita depois, em ambiente isolado.
- **Fora do escopo:** `delete_user` continuar apagando as tasks do usuário (comportamento atual preservado). CORS aberto para qualquer origem (`app.py:15`) não foi classificado nem alterado.
- **Versões:** o `requirements.txt` fixa Flask 3.0.0 e flask-cors 4.0.0; não consultei a documentação dessas versões nem verifiquei advisories de segurança.

## Plano e validação

1. Baseline: ambiente isolado (venv temporário fora do repositório), banco temporário e uma sequência de 45 requisições registrada no código original.
2. Estrutura: manter `models/` e `routes/` (as views), e adicionar `config/`, `controllers/`, `repositories/`, `middlewares/`. `app.py` passa a ter `create_app()` como composition root.
3. Corrigir C1 a C5, depois H1 e os MEDIUM e LOW.
4. Revalidar o boot e todos os endpoints contra a baseline.

Mudanças de contrato propostas (aprovadas pelo usuário, incluindo autenticação por token assinado exigido em todos os endpoints exceto `/`, `/health`, `/login` e `POST /users`): remover `password` das respostas; trocar MD5 por hash com salt, com migração no login; role inicial controlado pelo servidor; paginação opcional; seed que recusa banco com dados; remover dependências não usadas.

---

# Estado após a Fase 3

Validação em ambiente isolado: venv temporário fora do repositório (Flask 3.0.0, Flask-SQLAlchemy 3.1.1, SQLAlchemy 2.1.9, flask-cors 4.0.0), banco SQLite temporário e servidor em 127.0.0.1.

- `python -m unittest discover -s tests -t .`: 23 testes de API, todos aprovados.
- Boot com `python app.py` (`Debug mode: off`, escutando só em 127.0.0.1) e a mesma sequência de 45 requisições da baseline reexecutada, com timestamps e tokens normalizados: 40 respostas idênticas e 5 divergentes, todas explicadas.
  - Itens 15 e 21: 500 (HTML do debugger) agora é 400 em JSON.
  - Item 32: o cadastro anônimo de `admin` respondia 201 e agora responde 403.
  - Item 35: o relatório difere apenas por `total_users` e `user_productivity` terem 4 usuários em vez de 5, consequência direta do item 32.
  - Item 45: a rota inexistente passou de HTML para JSON.
- Sem token ou com o token falso antigo: 401. Token assinado: 200. Log do servidor sem `Traceback`. Hashes no banco com prefixo `scrypt`.
- `app.py` instanciado com `DeprecationWarning` tratado como erro, sem nenhum aviso.

| ID | Estado | Evidência |
|---|---|---|
| C1 | Corrigido | `SECRET_KEY` e SMTP vêm de `config/settings.py`; busca no código pelos valores antigos: 0 ocorrências |
| C2 | Corrigido | `werkzeug.security` (scrypt) com salt; hash MD5 legado trocado no login (teste e banco real). O MD5 sobrevive só em `User.check_password`, para verificar hashes antigos |
| C3 | Corrigido | `User.to_dict()` sem `password`; testes percorrem listagem, detalhe, criação e atualização; o servidor real não devolve o campo |
| C4 | Corrigido | token assinado (`itsdangerous`); 401 sem token, com token falso, adulterado ou expirado; role só definido por admin; alteração e exclusão de usuário só pelo próprio ou admin (testes e servidor real) |
| C5 | Corrigido | debug desligado por padrão, bind em 127.0.0.1 (`Debug mode: off` no boot real) |
| H1 | Corrigido | `controllers/` com as regras e `repositories/` com o acesso a dados; as rotas só adaptam HTTP |
| H2 | **Falso positivo** | a baseline mostrou `category_id: null`; nenhuma mudança necessária. O teste `test_excluir_categoria_zera_a_referencia_das_tasks` documenta o comportamento |
| M1 | Corrigido | `GET /tasks` com `joinedload`: no máximo 3 queries para 12 tasks (teste); agregações nos relatórios e contagens |
| M2 | Corrigido | `Task.is_overdue`, `Task.to_dict` e `parse_task_fields` únicos |
| M3 | Corrigido | `priority` textual, filtros numéricos inválidos, corpo ausente e cor inválida retornam 400 (testes e servidor real) |
| M4 | Corrigido | sem `except:` nus; `ApiError` e handler central; 500 genérico com log do erro (teste que força uma falha real) |
| M5 | Corrigido | `config/settings.py`, `create_app()` e `create_all` fora do import |
| M6 | Corrigido | `page` e `per_page` opcionais, máximo 100; sem os parâmetros, a listagem completa continua igual (testes) |
| M7 | Corrigido | `db.session.get`, `select` e `utc_now()`; sem `Query.get` nem `utcnow` no código (busca) e sem `DeprecationWarning` ao instanciar |
| M8 | Corrigido | o seed recusa banco com dados e aceita `--reset` (teste e execução real) |
| L1 | Corrigido | nomes descritivos nos novos módulos |
| L2 | Corrigido | `models/constants.py` |
| L3 | Parcial | `logging` na aplicação; os `print` restantes são a saída do script `seed.py` |
| L4 | Parcial | `helpers.py` e imports sem uso removidos, e dependências não usadas fora do `requirements.txt`. `NotificationService` foi mantido (agora com credenciais por configuração) e continua sem ser usado pelas rotas |

Mudanças de contrato aplicadas (aprovadas): autenticação por token assinado; `password` fora das respostas; hash com salt e migração no login; role definido só por admin; erros em JSON; mensagem de data inválida unificada; cor de categoria no formato `#RRGGBB`; paginação opcional; seed protegido; `marshmallow`, `requests` e `python-dotenv` removidos do `requirements.txt`.
