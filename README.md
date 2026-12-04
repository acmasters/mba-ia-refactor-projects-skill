# Criação de Skills — Refatoração Arquitetural Automatizada

## Skill disponível

A skill [refactor-arch](.claude/skills/refactor-arch/SKILL.md) foi criada para o [Claude Code](https://code.claude.com/docs/en/skills) e copiada para `.claude/skills/refactor-arch/` dentro de cada projeto, para que cada um possa ser aberto e usado de forma independente.

Com o Claude Code instalado, configurado e autenticado, execute no terminal:

```bash
cd code-smells-project
claude "/refactor-arch"
```

Para os demais exemplos, inicie o comando de dentro de `ecommerce-api-legacy` ou `task-manager-api`. Também é possível informar um caminho com `/refactor-arch caminho/do/projeto` em uma sessão Claude Code. Para outro repositório, copie o diretório `.claude/skills/refactor-arch/` para a mesma localização nesse repositório ou instale-o em `~/.claude/skills/refactor-arch/`.

A análise e o relatório são apresentados sem alteração de arquivos. A skill espera confirmação explícita antes de fazer a baseline e modificar o projeto; mudanças incompatíveis e operações potencialmente destrutivas exigem autorização adicional. A cobertura e o resultado dependem das ferramentas e do ambiente disponíveis e devem ser verificados em cada execução.

## Análise Manual

Os achados abaixo foram levantados pela leitura dos projetos antes da refatoração. Os relatórios completos, com arquivos, linhas, evidências e limitações, estão em [`reports/`](reports/).

### Projeto 1 — `code-smells-project`

- **CRITICAL:** SQL montado por concatenação com dados da requisição; endpoints administrativos de consulta SQL e reset do banco sem autenticação; segredo hardcoded exposto em `/health`; senhas em texto puro retornadas pela API; debugger ativo em todas as interfaces.
- **HIGH:** `models.py` mistura persistência, regras e serialização; rotas/controllers acessam o banco diretamente; conexão global compartilhada; criação de pedido sem transação.
- **MEDIUM:** consultas N+1, validação frágil de entradas e respostas de erro que expõem exceções internas.
- **LOW:** valores mágicos, `print` usado como logging, nomes pouco descritivos e imports sem uso.

Esses problemas foram relevantes porque permitiam acesso e alteração não autorizados dos dados, expunham credenciais e dificultavam isolar e testar as regras de negócio.

### Projeto 2 — `ecommerce-api-legacy`

- **CRITICAL:** credenciais e chave de pagamento hardcoded; logs com número de cartão e chave do gateway; hash de senha previsível e senha padrão; endpoints administrativos sem autenticação; uma classe concentra schema, rotas, SQL e pagamento.
- **HIGH:** checkout cria usuário antes de validar pagamento e grava dados relacionados sem transação; exclusão deixa dados órfãos; dependências concretas tornam os testes difíceis.
- **MEDIUM:** relatório com consultas N+1 e callbacks aninhados, validação mínima e erros inconsistentes.
- **LOW:** nomes opacos, valores mágicos, `console.log` e código/configuração sem uso.

O impacto principal era a exposição de credenciais e dados financeiros, além de persistência parcial e baixa testabilidade do fluxo crítico de checkout.

### Projeto 3 — `task-manager-api`

- **CRITICAL:** segredos hardcoded; senhas com MD5 sem salt e hashes devolvidos pela API; falta de autenticação/autorização permitia escalada para admin; debugger acessível pela rede.
- **HIGH:** regras e persistência dentro das rotas, apesar da existência de pastas por camada.
- **MEDIUM:** consultas N+1, validações que resultavam em 500, tratamento genérico de exceções, configuração sem app factory, ausência de paginação, APIs obsoletas confirmadas e seed destrutivo sem proteção.
- **LOW:** nomes e valores mágicos, `print` em vez de logging e código morto/dependências sem uso.

A inspeção mostrou que a presença de `models/`, `routes/` e `services/` não garantia separação: regras, consultas e validações ainda estavam concentradas nos handlers.

## Construção da Skill

A skill foi organizada em `SKILL.md` e cinco referências Markdown especializadas:

- `analise.md`: heurísticas e evidências para identificar stack, arquitetura, contratos e testes sem presumir que nomes de diretórios comprovam responsabilidades.
- `antipadroes.md`: sinais de detecção e severidades para segurança, arquitetura, integridade, desempenho, validação, qualidade e APIs obsoletas.
- `relatorio.md`: formato consistente para achados únicos, contagens, limitações e estado após a execução.
- `mvc.md`: responsabilidades adaptáveis de Model, View/Routes, Controller e composição/infraestrutura.
- `playbook.md`: transformações com exemplos antes/depois e passos de baseline e validação.

O `SKILL.md` impõe três fases sequenciais: análise somente leitura; auditoria com plano e confirmação explícita antes de escrever; e refatoração incremental seguida de testes, boot e verificação das interfaces. As referências orientam a adaptação à linguagem e ao framework, preservando contratos e separações úteis, em vez de impor uma árvore de diretórios idêntica. Também exigem evidência verificável, sanitização de segredos, ambiente isolado e comunicação clara de validações parciais ou não executadas.

O catálogo inclui detecção de APIs obsoletas, mas exige confirmar símbolo e versão antes de classificar um achado. A skill não afirma que a auditoria é exaustiva nem que todos os problemas foram eliminados sem evidência; isso evitou, por exemplo, manter como defeito um falso positivo identificado no projeto 3.

## Resultados

### Projeto 1 — `code-smells-project`

- **Auditoria:** 19 achados — 6 CRITICAL, 4 HIGH, 5 MEDIUM e 4 LOW.
- **Antes → depois:** monólito plano em quatro módulos → `config/`, models por domínio, controllers, `views/`, middleware de erros e `app.py` como composition root.
- **Validação:** 24 testes aprovados; 14 verificações de equivalência dos models; servidor iniciado em `127.0.0.1` e 24 requisições reais aos 16 endpoints originais com status esperado.
- **Resultado:** corrigidos C1–C6, H1–H4, M1–M3, M5 e L1/L4. M4 ficou parcial porque o ramo 500 inesperado não foi provocado por falha real; L2 ficou parcial porque a devolução de estoque continua não implementada; L3 ficou parcial porque os parâmetros `id` das rotas foram mantidos.

### Projeto 2 — `ecommerce-api-legacy`

- **Auditoria:** 18 achados — 5 CRITICAL, 5 HIGH, 4 MEDIUM e 4 LOW.
- **Antes → depois:** três arquivos com `AppManager` centralizador → configuração, models, serviço de pagamento, controllers, views, middlewares e composition root em `src/app.js`.
- **Validação:** 10 testes de API aprovados; servidor iniciado e sequência de 10 requisições repetida. Respostas de sucesso e IDs de matrícula foram preservados; logs sem cartão completo nem chave.
- **Resultado:** checkout transacional e gateway injetável; autenticação administrativa, senhas com `scrypt`, exclusão consistente e relatório ordenado. M3 ficou parcial porque o ramo 500 inesperado não foi exercitado; L1 ficou parcial para preservar nomes de payload já contratados; o rollback em falha injetada não foi verificado.

### Projeto 3 — `task-manager-api`

- **Auditoria:** 18 achados confirmados — 5 CRITICAL, 1 HIGH, 8 MEDIUM e 4 LOW. O H2 inicialmente reportado foi corrigido como falso positivo após a baseline demonstrar que o ORM já zerava `category_id` ao excluir uma categoria.
- **Antes → depois:** organização parcial com regras nas rotas → `config/`, controllers, repositories, autenticação e tratamento central de erros; models e rotas existentes foram mantidos onde adequados.
- **Validação:** 23 testes de API aprovados; boot em `127.0.0.1` e repetição da sequência de 45 requisições. 40 respostas foram idênticas e as 5 divergências foram explicadas por validações mais seguras, proteção de role e respostas JSON.
- **Resultado:** autenticação assinada, hash com migração de MD5, paginação opcional e APIs atuais do SQLAlchemy/Python. L3 ficou parcial porque os `print` restantes pertencem ao script `seed.py`; L4 ficou parcial porque `NotificationService` foi mantido embora não seja usado pelas rotas.

As evidências e limitações detalhadas de cada execução estão nos relatórios [`audit-project-1.md`](reports/audit-project-1.md), [`audit-project-2.md`](reports/audit-project-2.md) e [`audit-project-3.md`](reports/audit-project-3.md). Os relatórios registram logs e resultados de execução; não foram adicionadas capturas de tela.

**Checklist resumido:** nos três projetos, a stack foi identificada; a auditoria encontrou mais de cinco achados incluindo CRITICAL/HIGH; a refatoração foi validada com testes e inicialização; e as interfaces foram comparadas com a baseline, com diferenças documentadas quando aplicável. Nenhum projeto foi declarado livre de todos os anti-patterns.

Neste desafio, você vai criar uma Skill que automatiza esse processo — analisando, auditando e refatorando qualquer projeto para o padrão MVC, independente da tecnologia.

## Objetivo

Você deve entregar uma Skill capaz de:

- Analisar uma codebase detectando linguagem, framework e arquitetura atual
- Identificar anti-patterns e code smells, classificando por severidade com arquivo e linha exatos
- Gerar um relatório de auditoria estruturado com todos os achados
- Refatorar o projeto para o padrão MVC (Model-View-Controller), eliminando os problemas encontrados
- Validar o resultado garantindo que a aplicação continua funcionando após as mudanças

A skill deve ser agnóstica de tecnologia, funcionando com diferentes linguagens e frameworks.

## Contexto

### Definição de Severidades

Para padronizar a sua auditoria e os relatórios gerados pela IA, utilize a seguinte escala de classificação baseada em problemas de MVC e SOLID:

- **CRITICAL:** Falhas graves de arquitetura ou segurança que impedem o funcionamento correto, expõem dados sensíveis (ex: credenciais hardcoded, SQL Injection) ou violam completamente a separação de responsabilidades (ex: "God Class" contendo banco de dados, lógicas complexas e roteamento no mesmo arquivo).
- **HIGH:** Fortes violações do padrão MVC ou princípios SOLID que dificultam muito a manutenção e testes (ex: lógicas de negócio pesadas presas dentro de Controllers, forte acoplamento sem Injeção de Dependência, ou uso de estado global mutável em toda a aplicação).
- **MEDIUM:** Problemas de padronização, duplicação de código ou gargalos de performance moderada (ex: Queries N+1 no banco de dados, uso inadequado de middlewares, validações ausentes nas rotas).
- **LOW:** Melhorias de legibilidade, nomenclatura de variáveis ruins, ou "magic numbers" soltos pelo código.

### Exemplo de Uso no CLI

```bash
# Executar a skill no projeto com problemas
cd code-smells-project
claude "/refactor-arch"
```

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python
Framework:      Flask 3.1.1
Dependencies:  flask-cors
Domain:        E-commerce API (produtos, pedidos, usuários)
Architecture:  Monolítica — tudo em 4 arquivos, sem separação de camadas
Source files:  4 files analyzed
DB tables:     produtos, usuarios, pedidos, itens_pedido
================================
```

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask
Files:   4 analyzed | ~800 lines of code

## Summary
CRITICAL: 4 | HIGH: 5 | MEDIUM: 2 | LOW: 3

## Findings

### [CRITICAL] God Class / God Method
File: models.py:1-350
Description: Arquivo único contém toda lógica de negócio, queries SQL, validação e formatação para 4 domínios diferentes.
Impact: Impossível testar em isolamento, qualquer mudança afeta tudo.
Recommendation: Separar em models e controllers por domínio.

### [CRITICAL] Hardcoded Credentials
File: app.py:8
Description: SECRET_KEY hardcoded como 'minha-chave-super-secreta-123'
...

================================
Total: 14 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
> y
```

```
[... refatoração executada ...]

================================
PHASE 3: REFACTORING COMPLETE
================================
## New Project Structure
src/
├── config/settings.py
├── models/
│   ├── produto_model.py
│   └── usuario_model.py
├── views/
│   └── routes.py
├── controllers/
│   ├── produto_controller.py
│   └── pedido_controller.py
├── middlewares/error_handler.py
└── app.py (composition root)

## Validation
  ✓ Application boots without errors
  ✓ All endpoints respond correctly
  ✓ Zero anti-patterns remaining
================================
```

## Tecnologias obrigatórias

- **Ferramenta:** uma das três opções abaixo (não são aceitas outras ferramentas):
  - Claude Code
  - Gemini CLI
  - OpenAI Codex
- **Recurso:** Custom Skills (ou o equivalente na ferramenta escolhida)
- **Formato dos arquivos de referência:** Markdown
- **Projetos-alvo:** Python/Flask (2 projetos) e Node.js/Express (1 projeto) (fornecidos no repositório base)

> **Nota sobre a ferramenta:** Os exemplos deste documento usam o Claude Code (`.claude/skills/`) como referência, pois é a ferramenta utilizada no curso. Se você optar por Gemini CLI ou Codex, adapte o nome da pasta e o comando de invocação conforme a convenção dela — o conceito de skill e a estrutura interna (SKILL.md + arquivos de referência) permanecem os mesmos.

## Requisitos

### 1. Análise Manual dos Projetos

Antes de criar a skill, você deve entender os problemas que ela vai resolver.

**Tarefas:**

- Analisar o projeto `code-smells-project/` (Python/Flask — API de E-commerce)
- Analisar o projeto `ecommerce-api-legacy/` (Node.js/Express — LMS API com fluxo de checkout)
- Analisar o projeto `task-manager-api/` (Python/Flask — API de Task Manager)

Para cada projeto, identificar e documentar no mínimo 5 problemas, incluindo pelo menos:

- 1 de severidade CRITICAL ou HIGH
- 2 de severidade MEDIUM
- 2 de severidade LOW

Documentar os achados na seção "Análise Manual" do seu `README.md`

> **Dica:** Não precisa encontrar todos os problemas — foque nos que têm maior impacto arquitetural. Use os projetos como insumo para entender quais padrões sua skill precisa detectar.

> **Por que 3 projetos?** Dois são Python/Flask (com níveis de organização diferentes) e um é Node.js/Express. Sua skill precisa funcionar nos 3 para provar que é verdadeiramente agnóstica de tecnologia — lidando tanto com código completamente desestruturado quanto com projetos que já possuem alguma separação de camadas.

### 2. Criação da Skill

Agora que você conhece os problemas, crie uma skill que os detecte, gere um relatório de auditoria e corrija automaticamente.

**Tarefas:**

Criar a skill dentro do projeto `code-smells-project/` e implementar o SKILL.md com 3 fases sequenciais:

- **Fase 1 — Análise:** Detectar stack, mapear arquitetura atual, imprimir resumo
- **Fase 2 — Auditoria:** Cruzar código contra catálogo de anti-patterns, gerar relatório, pedir confirmação
- **Fase 3 — Refatoração:** Reestruturar para o padrão MVC, validar que funciona

Criar arquivos de referência em Markdown que forneçam à skill o conhecimento necessário para executar as 3 fases. Os arquivos devem cobrir **obrigatoriamente** as seguintes áreas de conhecimento:

| Área de conhecimento | O que deve conter |
|---|---|
| Análise de projeto | Heurísticas para detecção de linguagem, framework, banco de dados e mapeamento de arquitetura |
| Catálogo de anti-patterns | Anti-patterns com sinais de detecção e classificação de severidade |
| Template de relatório | Formato padronizado do relatório de auditoria (Fase 2) |
| Guidelines de arquitetura | Regras do padrão MVC alvo (camadas Models, Views/Routes e Controllers, responsabilidades de cada uma) |
| Playbook de refatoração | Padrões concretos de transformação para cada anti-pattern (com exemplos de código) |

> **Nota:** Você tem liberdade para organizar os arquivos de referência como preferir — pode usar os nomes e a quantidade de arquivos que fizer sentido para sua skill. O importante é que todas as 5 áreas de conhecimento estejam cobertas. O nome da skill (`refactor-arch`) e o arquivo `SKILL.md` são obrigatórios e não devem ser alterados. O path da skill segue a convenção da ferramenta escolhida (no Claude Code, por exemplo, é `.claude/skills/refactor-arch/`).

**Requisitos da skill:**

- Deve ser agnóstica de tecnologia — deve funcionar corretamente nos 3 projetos fornecidos, independente da stack ou nível de organização
- O catálogo de anti-patterns deve conter no mínimo 8 anti-patterns com severidade distribuída (CRITICAL, HIGH, MEDIUM, LOW)
- O catálogo deve incluir detecção de APIs deprecated — identificar uso de APIs obsoletas e recomendar o equivalente moderno
- O playbook deve ter no mínimo 8 padrões de transformação com exemplos de código antes/depois
- A Fase 2 deve pausar e pedir confirmação antes de modificar qualquer arquivo
- A Fase 3 deve validar o resultado (boot da aplicação + endpoints funcionando)

### 3. Execução da Skill

Execute sua skill nos 3 projetos e valide que ela funciona em todas as stacks.

#### Projeto 1 — code-smells-project (Python/Flask)

Invocar a skill no Claude Code:

```bash
claude "/refactor-arch"
```

> **Nota:** O comando acima é o exemplo com Claude Code. Se você estiver usando Gemini CLI ou Codex, utilize o comando equivalente para invocar uma skill na sua ferramenta.

- Verificar que a Fase 1 detecta corretamente a stack e imprime o resumo
- Verificar que a Fase 2 encontra no mínimo 5 dos problemas documentados na sua análise manual
- Confirmar a execução da Fase 3
- Verificar que a Fase 3:
  - Cria a estrutura de diretórios baseada em MVC
  - A aplicação inicia sem erros
  - Os endpoints originais continuam respondendo
- Salvar o relatório de auditoria (output da Fase 2) em `reports/audit-project-1.md`
- Commitar o código refatorado do projeto no repositório

#### Projeto 2 — ecommerce-api-legacy (Node.js/Express)

Prove que sua skill é reutilizável em outro projeto de backend, mas com stack diferente.

- Copiar a pasta `.claude/skills/refactor-arch/` para dentro de `ecommerce-api-legacy/`
- Invocar a skill:

```bash
cd ../ecommerce-api-legacy
claude "/refactor-arch"
```

- Verificar que as 3 fases executam corretamente neste projeto
- Salvar o relatório em `reports/audit-project-2.md`
- Commitar o código refatorado do projeto no repositório

#### Projeto 3 — task-manager-api (Python/Flask)

Agora o teste com um projeto Python/Flask que já possui alguma organização de camadas (models, routes, services, utils).

- Copiar a pasta `.claude/skills/refactor-arch/` para dentro de `task-manager-api/`
- Invocar a skill:

```bash
cd ../task-manager-api
claude "/refactor-arch"
```

- Verificar que:
  - A Fase 1 detecta corretamente Python/Flask como stack e identifica o domínio de Task Manager
  - A Fase 2 identifica problemas mesmo em um projeto parcialmente organizado
  - A Fase 3 melhora a estrutura sem quebrar a aplicação (todos os endpoints devem continuar respondendo)
- Salvar o relatório em `reports/audit-project-3.md`
- Commitar o código refatorado do projeto no repositório

> **Nota:** Este projeto já possui alguma separação de camadas, mas isso não significa que a arquitetura está adequada. A skill deve identificar tanto problemas de código (segurança, performance, qualidade) quanto oportunidades de melhoria arquitetural. Se houver mudanças estruturais necessárias, a skill deve propô-las e executá-las.

#### Validação

Para cada projeto refatorado, valide o seguinte checklist:

```markdown
## Checklist de Validação

### Fase 1 — Análise
- [ ] Linguagem detectada corretamente
- [ ] Framework detectado corretamente
- [ ] Domínio da aplicação descrito corretamente
- [ ] Número de arquivos analisados condiz com a realidade

### Fase 2 — Auditoria
- [ ] Relatório segue o template definido nos arquivos de referência
- [ ] Cada finding tem arquivo e linhas exatos
- [ ] Findings ordenados por severidade (CRITICAL → LOW)
- [ ] Mínimo de 5 findings identificados
- [ ] Detecção de APIs deprecated incluída (se aplicável)
- [ ] Skill pausa e pede confirmação antes da Fase 3

### Fase 3 — Refatoração
- [ ] Estrutura de diretórios segue padrão MVC
- [ ] Configuração extraída para módulo de config (sem hardcoded)
- [ ] Models criados para abstrair dados
- [ ] Views/Routes separadas para visualização ou roteamento
- [ ] Controllers concentram o fluxo da aplicação
- [ ] Error handling centralizado
- [ ] Entry point claro
- [ ] Aplicação inicia sem erros
- [ ] Endpoints originais respondem corretamente
```

> **Dica:** Se a skill não detectou problemas suficientes ou a refatoração falhou, ajuste os arquivos de referência e execute novamente. É normal precisar de 2-4 iterações.

## Entregável

Repositório público no GitHub (fork do repositório base) contendo:

- Skill completa em `.claude/skills/refactor-arch/` (dentro dos 3 projetos)
- Código refatorado dos 3 projetos (resultado da execução da Fase 3, commitado no repositório)
- Relatórios de auditoria em `reports/` (3 arquivos)
- `README.md` atualizado

### Estrutura do repositório

Faça um fork do repositório base contendo os três projetos com code smells.

> **Nota:** A estrutura abaixo usa Claude Code como exemplo (`.claude/skills/`). Se estiver usando outra ferramenta, adapte os caminhos conforme a convenção dela.

```
desafio-skills/
├── README.md                              # Sua documentação
│
├── code-smells-project/                   # Projeto 1 — Python/Flask (API de E-commerce)
│   ├── .claude/
│   │   └── skills/
│   │       └── refactor-arch/             # ← SUA SKILL AQUI
│   │           ├── SKILL.md
│   │           └── (arquivos de referência)
│   ├── app.py
│   ├── controllers.py
│   ├── models.py
│   ├── database.py
│   └── requirements.txt
│
├── ecommerce-api-legacy/                  # Projeto 2 — Node.js/Express (LMS API com checkout)
│   ├── .claude/
│   │   └── skills/
│   │       └── refactor-arch/             # ← CÓPIA DA SKILL
│   │           └── ...
│   ├── src/
│   │   ├── app.js
│   │   ├── AppManager.js
│   │   └── utils.js
│   ├── api.http
│   └── package.json
│
├── task-manager-api/                      # Projeto 3 — Python/Flask (API de Task Manager)
│   ├── .claude/
│   │   └── skills/
│   │       └── refactor-arch/             # ← CÓPIA DA SKILL
│   │           └── ...
│   ├── app.py
│   ├── database.py
│   ├── seed.py
│   ├── requirements.txt
│   ├── models/
│   ├── routes/
│   ├── services/
│   └── utils/
│
└── reports/                               # Relatórios gerados
    ├── audit-project-1.md                 # Saída da Fase 2 no projeto 1
    ├── audit-project-2.md                 # Saída da Fase 2 no projeto 2
    └── audit-project-3.md                 # Saída da Fase 2 no projeto 3
```

**O que você vai criar:**

- `.claude/skills/refactor-arch/` — A skill completa (SKILL.md + arquivos de referência)
- Código refatorado dos 3 projetos — resultado da execução da Fase 3, commitado no repositório
- `reports/audit-project-{1,2,3}.md` — Relatório de auditoria de cada projeto
- `README.md` — Documentação do seu processo

**O que já vem pronto:**

- `code-smells-project/` — API de E-commerce Python/Flask com code smells intencionais
- `ecommerce-api-legacy/` — LMS API Node.js/Express (com fluxo de checkout) e problemas de implementação
- `task-manager-api/` — API de Task Manager Python/Flask com organização parcial e problemas de segurança/qualidade

> **Dica:** Cada projeto contém problemas intencionais de diferentes severidades (CRITICAL, HIGH, MEDIUM, LOW), incluindo falhas de segurança, violações arquiteturais e problemas de qualidade de código. Parte do desafio é identificá-los por conta própria através da análise manual do código.

### README.md deve conter

**A) Seção "Análise Manual":**

- Lista dos problemas identificados manualmente em cada projeto
- Classificação por severidade
- Justificativa de por que cada problema é relevante

**B) Seção "Construção da Skill":**

- Decisões de design: como estruturou o SKILL.md e os arquivos de referência
- Quais anti-patterns incluiu no catálogo e por quê
- Como garantiu que a skill é agnóstica de tecnologia
- Desafios encontrados e como resolveu

**C) Seção "Resultados":**

- Resumo dos relatórios de auditoria dos 3 projetos (quantos findings por severidade em cada)
- Comparação antes/depois da estrutura de cada projeto
- Checklist de validação preenchido para cada projeto
- Screenshots ou logs mostrando as aplicações rodando após refatoração
- Observações sobre como a skill se comportou em stacks diferentes

**D) Seção "Como Executar":**

- Pré-requisitos (a ferramenta escolhida — Claude Code, Gemini CLI ou Codex — instalada e configurada)
- Comandos para executar a skill em cada projeto
- Como validar que a refatoração funcionou

### Ordem de execução sugerida

**1. Analisar os projetos manualmente**

Leia o código dos três projetos e documente os problemas encontrados.

**2. Criar a skill**

Escreva o SKILL.md e os arquivos de referência.

**3. Executar nos 3 projetos**

```bash
# Projeto 1
cd code-smells-project
claude "/refactor-arch"

# Projeto 2
cd ../ecommerce-api-legacy
claude "/refactor-arch"

# Projeto 3
cd ../task-manager-api
claude "/refactor-arch"
```

Salve a saída da Fase 2 de cada projeto em `reports/audit-project-{1,2,3}.md`.

**4. Iterar**

Se a skill não detectou problemas suficientes ou a refatoração falhou, ajuste os arquivos de referência e execute novamente. É normal precisar de 2-4 iterações.

## Critérios de Aceite

A skill deve atingir os seguintes mínimos em **todos os 3 projetos**:

| Critério | Requisito |
|---|---|
| Fase 1 detecta stack corretamente | OBRIGATÓRIO (3/3 projetos) |
| Fase 2 encontra >= 5 findings | OBRIGATÓRIO (3/3 projetos) |
| Fase 2 inclui pelo menos 1 CRITICAL ou HIGH | OBRIGATÓRIO (3/3 projetos) |
| Fase 3 aplicação funciona após refatoração | OBRIGATÓRIO (3/3 projetos) |

**IMPORTANTE:** Todos os critérios devem ser atingidos nos 3 projetos, não apenas em um!

> **Sobre o projeto 3 (task-manager-api):** Este projeto já possui alguma organização. "aplicação funciona" significa que a API inicia sem erros e todos os endpoints continuam respondendo corretamente.

## Referências

- [Claude Code: Skills](https://docs.anthropic.com/en/docs/claude-code/skills) — Documentação oficial sobre como criar e estruturar Skills
- [Claude Code: Overview](https://docs.anthropic.com/en/docs/claude-code/overview) — Visão geral do Claude Code e suas capacidades
- [The Complete Guide to Building Skills for Claude (PDF)](https://resources.anthropic.com/hubfs/The-Complete-Guide-to-Building-Skill-for-Claude.pdf) — Guia completo da Anthropic sobre construção de Skills
- [Equipping Agents for the Real World with Agent Skills](https://claude.com/blog/equipping-agents-for-the-real-world-with-agent-skills) — Blog oficial da Anthropic sobre Agent Skills

---

## Dicas Finais

- **Comece pela análise manual** — entender os problemas profundamente é essencial para criar uma skill que os detecte.
- **O SKILL.md é um prompt** — ele instrui o agente sobre o que fazer, enquanto os arquivos de referência fornecem o conhecimento de domínio.
- **Seja específico nos sinais de detecção** — "código ruim" não ajuda; "query SQL dentro de loop for" é acionável.
- **Teste incrementalmente** — não tente criar a skill perfeita de primeira.
- **A skill deve ser copiável** — se ela só funciona em um projeto específico, está acoplada demais. Teste nos 3 projetos para validar.
- **Projetos diferentes exigem adaptação** — a Fase 3 de um projeto já parcialmente organizado não vai ter as mesmas transformações de um monolito. Sua skill deve se adaptar ao contexto.
- **Pedir confirmação na Fase 2 é obrigatório** — o humano deve revisar o relatório antes de qualquer modificação.
- **Consulte as referências do curso** — revise a documentação oficial da ferramenta escolhida e os materiais das aulas para relembrar a estrutura e anatomia de uma skill.