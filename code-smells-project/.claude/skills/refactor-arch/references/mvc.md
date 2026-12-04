# Arquitetura MVC adaptável

MVC descreve responsabilidades, não obriga uma árvore fixa nem um framework específico:

- **Model:** estado e regras do domínio, contratos de persistência e invariantes. Adaptadores/repositórios implementam acesso a dados; não dependem de requisições ou respostas de transporte.
- **View:** apresentação e adaptação de interface: rotas, serialização, templates, respostas HTTP/CLI ou eventos conforme a aplicação. Não contém regras de negócio nem SQL.
- **Controller:** recebe entrada adaptada, coordena casos de uso, transações e tratamento de resultados. Regras complexas podem ficar em serviços de domínio ou aplicação. Não dependa do nome da pasta para definir a responsabilidade.
- **Composição e infraestrutura:** configure dependências, banco, autenticação, logs e tratamento de erros em pontos apropriados do framework. Injete dependências onde isso simplificar isolamento; preserve ciclo de vida e contexto de requisição.

O fluxo típico é entrada → view/rota → controller/caso de uso → model/repositório → resposta. Alguns frameworks chamam handlers de controller ou usam uma view para coordenar requisições: preserve suas convenções e explique o mapeamento. Uma API pode ter serializadores como views; não invente interface gráfica.

Prefira módulos por domínio, preservando estruturas que já funcionam. Use configuração externa sem credenciais de fallback e mantenha defaults seguros e documentados; não exponha erros internos. Preserve assinaturas, payloads, status, autenticação, transações e comportamento de deploy. Quando segurança exigir uma mudança incompatível, apresente a diferença e obtenha aprovação antes de alterar.
