# Análise de projeto

## Escopo e evidências

Resolva o projeto solicitado e inspecione sua estrutura e instruções locais. Use arquivos rastreados e arquivos relevantes não rastreados, sem presumir que tudo no diretório é código-fonte. Exclua `.git`, dependências, ambientes virtuais, caches, artefatos gerados e esta skill; informe quaisquer exclusões adicionais. Conte arquivos efetivamente lidos, por linguagem, e diferencie contagem de linhas medida de estimativa.

Busque manifests e seus imports, arquivos de configuração, documentação, entry points e testes. Use números de linha reais do estado analisado. Não leia nem reproduza valores de `.env`, chaves ou dados reais desnecessariamente. Identifique:

| Aspecto | Evidências e cuidados |
|---|---|
| Linguagens | Extensões e conteúdo; identifique projetos poliglotas. |
| Runtime e dependências | Manifests, lockfiles e configuração; diferencie versão declarada, resolvida e instalada. |
| Framework | Imports, configuração e registro de rotas; não infira versão só pelo nome. |
| Persistência | Drivers, ORM, configurações, migrações e schemas; não conecte a bancos reais para descobrir tabelas. |
| Domínio | Entidades, casos de uso, interfaces e documentação; marque inferências. |
| Arquitetura | Entry point, handlers, modelos, serviços, dados, integrações e dependências entre eles. |
| Contratos | Rotas/métodos, CLI, eventos ou UI, formato de entrada/saída, erros, autenticação e efeitos persistentes. |
| Validação | Frameworks de teste, comandos disponíveis, fixtures, requisitos de execução e efeitos colaterais. |

Mapeie cada fluxo relevante da entrada até persistência e resposta, inclusive transações e tratamento de erros. Em Flask, considere `route`, `Blueprint` e `add_url_rule`; em Express, `app`/`router`, handlers e middlewares. Para outras stacks, identifique os mecanismos equivalentes. Conte registros reais, não apenas padrões de busca. Não trate estes exemplos como lista exaustiva.

## Saída da fase 1

Apresente projeto e escopo, linguagens e versões com fonte, frameworks/dependências, domínio, armazenamento, arquitetura e fluxo atual, quantidade de arquivos lidos e exclusões, entradas/contratos e disponibilidade de testes. Indique dados desconhecidos ou inferidos e seus limites.
