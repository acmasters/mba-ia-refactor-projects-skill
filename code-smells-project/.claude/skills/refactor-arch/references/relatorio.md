# Modelo de relatório

Use este formato na conversa, sem valores sensíveis. Conte achados únicos por severidade; a soma deve ser igual ao total. Ordene CRITICAL, HIGH, MEDIUM, LOW e, dentro de cada grupo, por arquivo e linha.

```markdown
# Auditoria de arquitetura
Projeto: <nome> | Escopo: <caminho>
Stack: <linguagem, framework e versão comprovada ou desconhecida>
Arquivos examinados: <número> | Exclusões: <lista>
Arquitetura atual: <resumo e evidências>

## Resumo
CRITICAL: <n> | HIGH: <n> | MEDIUM: <n> | LOW: <n> | Total: <soma>

## Achados
### [<SEVERIDADE>] <ID> — <título>
- Local: <caminho-relativo>:<linha-inicial>[-<linha-final>]
- Evidência: <descrição verificável e sanitizada>
- Impacto: <impacto concreto>
- Recomendação: <ação compatível com a stack>
- Outros locais: <caminho:linha, se houver>

## Cobertura e limitações
<partes não examinadas, dependências indisponíveis e hipóteses não confirmadas>

## Plano e validação
<ordem de correção, riscos, mudanças de contrato propostas e testes>
```

Após a execução, acrescente o estado de cada ID, arquivos alterados, comandos e resultados da baseline e da validação, comparação dos contratos e falhas ou testes não executados. Não altere retroativamente a contagem da auditoria original.
