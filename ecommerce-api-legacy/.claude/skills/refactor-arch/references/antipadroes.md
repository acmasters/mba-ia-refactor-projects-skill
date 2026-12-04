# Catálogo de auditoria

Um sinal é um candidato, não prova. Leia o contexto e demonstre impacto; reporte cada ocorrência real por arquivo e linha. A severidade depende de exposição e impacto, não apenas do nome do padrão. A ausência de ferramentas de segurança ou confirmação não prova ausência de vulnerabilidades. Não repita segredos.

| Problema | Sinais a investigar | Severidade inicial |
|---|---|---|
| Credenciais embutidas ou exposição de segredos | Chave/senha real em configuração ou log; avalie exposição e uso | CRITICAL |
| Injeção ou execução arbitrária | Entrada não confiável alcança SQL, comandos ou interpretador sem proteção | CRITICAL |
| Endpoint administrativo sem controle | Operação sensível acessível sem autenticação/autorização efetiva | CRITICAL |
| God class/módulo | Um mesmo fluxo concentra transporte, regras complexas, persistência e integrações | CRITICAL se a separação estiver completamente comprometida; senão HIGH |
| Regras de negócio no handler | Cálculo, decisões ou transação extensos misturados a HTTP/UI | HIGH |
| Acoplamento forte | Dependências concretas e criação de infraestrutura espalhadas, sem substituição viável para testes | HIGH |
| Estado global mutável | Dados compartilhados entre requisições/usuários sem isolamento | HIGH |
| Falhas na integridade | Escritas relacionadas sem atomicidade, erros ignorados ou perda de dados | HIGH, ou CRITICAL conforme impacto |
| Consultas N+1 | Consulta por elemento em laço; verifique fluxo e ORM | MEDIUM |
| Validação inadequada | Entradas inválidas alcançam domínio/dados; avalie segurança e impacto | MEDIUM; eleve se houver exploração demonstrada |
| Código duplicado | Mesma regra em caminhos independentes, com risco de divergência | MEDIUM |
| Tratamento de erros inconsistente | Exceções engolidas, erro interno exposto ou respostas contraditórias | MEDIUM; eleve quando houver risco grave |
| APIs obsoletas | Símbolo concreto e versão afetada; confirme em documentação oficial da versão usada antes de afirmar depreciação e indicar substituto compatível | MEDIUM por padrão; ajuste pelo impacto |
| Nomenclatura ou código morto | Nome opaco ou import/código sem uso comprovado | LOW |
| Valores mágicos | Literais de regra sem nome ou contexto que prejudicam entendimento | LOW; eleve se puderem causar falha material |

**Escala:** CRITICAL = falha grave funcional, arquitetural ou de segurança; HIGH = violação importante de MVC/SOLID ou integridade; MEDIUM = problema moderado de padronização, duplicação, desempenho ou validação; LOW = legibilidade e manutenção localizada.

Investigue autenticação, autorização, dados sensíveis, hashing, transações e confiabilidade sem explorar serviços reais. Informe ocorrências distintas, inclusive dentro do mesmo arquivo, mas não transforme mera preferência de estilo em vulnerabilidade. Se houver menos de cinco achados comprovados, registre o número real e a cobertura limitada.
