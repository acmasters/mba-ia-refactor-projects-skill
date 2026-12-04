# Playbook de transformação e validação

Os exemplos são esquemáticos: adapte sintaxe, versões, tipos, tratamento de erro e fronteiras ao projeto. Cada transformação depende de evidência e testes; não introduza mudanças de contrato por acidente.

## 1. Separar roteamento e caso de uso

Antes (Python):
```python
@app.post("/orders")
def order():
    total = sum(item["price"] for item in request.json["items"])
    db.save(total)
    return jsonify({"total": total})
```
Depois:
```python
@app.post("/orders")
def order():
    result = order_controller.create(request.get_json())
    return jsonify(result)
```
O controller valida e coordena o domínio e o repositório, preservando a resposta e a transação.

## 2. Isolar persistência de transporte

Antes (JavaScript):
```javascript
app.get('/users/:id', (req, res) => db.get('SELECT * FROM users WHERE id = ?', [req.params.id], respond(res)));
```
Depois:
```javascript
app.get('/users/:id', userController.get);
// userController chama userRepository.findById(id); o repositório executa a consulta.
```
Propague erros e mantenha o ciclo de vida da conexão e os campos retornados.

## 3. Injetar dependências no ponto de composição

Antes:
```javascript
function createOrder(data) {
  const repository = new OrderRepository(globalDb);
  return repository.save(data);
}
```
Depois:
```javascript
function createOrderService(repository) {
  return { create: data => repository.save(data) };
}
```
Construa e passe o repositório na inicialização; não transforme tudo em framework de DI.

## 4. Parametrizar consultas

Antes (Python):
```python
cursor.execute("SELECT * FROM users WHERE email = '" + email + "'")
```
Depois:
```python
cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
```
Use o placeholder do driver; identificadores dinâmicos exigem allowlist, não parâmetros de valor.

## 5. Externalizar segredo

Antes:
```python
app.config["SECRET_KEY"] = "hardcoded"
```
Depois:
```python
app.config["SECRET_KEY"] = os.environ["SECRET_KEY"]
```
Documente como configurar; valide na inicialização se obrigatório, sem fallback inseguro. Segredos já expostos podem precisar de rotação pelo responsável.

## 6. Eliminar N+1 sem mudar o contrato

Antes:
```python
for task in tasks:
    task.user_name = load_user(task.user_id).name
```
Depois:
```python
users = load_users_by_ids({task.user_id for task in tasks})
for task in tasks:
    task.user_name = users[task.user_id].name
```
Adapte para ausência de usuário, ordem, paginação e carregamento antecipado suportado pelo ORM.

## 7. Centralizar erros sem ocultar falhas

Antes:
```javascript
try { await service.run(); } catch (error) { res.json({ ok: true }); }
```
Depois:
```javascript
try { res.json(await service.run()); } catch (error) { next(error); }
```
Registre um middleware de erro com logs sanitizados e status apropriado; teste os caminhos de erro.

## 8. Proteger operações relacionadas por transação

Antes:
```python
save_order(order)
save_items(items)
```
Depois:
```python
with repository.transaction():
    repository.save_order(order)
    repository.save_items(items)
```
Use a API real de transação; confirme rollback, concorrência e efeitos externos antes de alterar semântica.

## 9. Nomear regras repetidas

Antes:
```python
if priority > 5:
    raise ValueError("invalid priority")
```
Depois:
```python
MAX_PRIORITY = 5
if priority > MAX_PRIORITY:
    raise ValueError("invalid priority")
```
Extraia uma regra compartilhada quando houver duplicação real; mantenha limites e mensagens existentes.

## 10. Substituir API obsoleta

Antes:
```python
user = User.query.get(user_id)
```
Depois, quando a versão instalada suportar a API SQLAlchemy 2.x:
```python
user = db.session.get(User, user_id)
```
Confirme depreciação e compatibilidade na documentação da versão identificada; teste ausência, sessão e erros. Não atualize dependências só para aplicar o exemplo.

## Baseline e verificação

1. Após aprovação, inventarie todas as interfaces e seus métodos, exemplos de sucesso e erro, autenticação, payloads, status, efeitos persistentes e regras. Crie testes de caracterização focados quando não houver testes adequados; documente comportamentos inseguros sem reproduzir segredos.
2. Use banco temporário ou em memória e dados fictícios; isole chamadas externas e pagamentos. Não use dados reais, altere bancos existentes, rode seeds destrutivos ou exponha serviços na rede sem autorização. Observe configuração hardcoded: se não for possível isolar com segurança, relate o bloqueio.
3. Registre comandos, ambiente, dependências, testes e resultados antes da mudança. Uma falha preexistente deve ser diferenciada de regressão. Se não for possível executar a baseline, deixe isso explícito e valide o que for seguro.
4. Depois da refatoração, execute a mesma baseline e os testes novos, build e lint aplicáveis. Inicie a aplicação em ambiente isolado e teste os endpoints/interfaces inventariados com casos válidos, inválidos e de erro, incluindo métodos com escrita somente em dados descartáveis. Compare contratos e efeitos; pare apenas o processo iniciado pela própria execução.
5. Informe quais interfaces foram testadas, quais não foram e por quê; reporte status de cada achado. Uma verificação parcial, teste ausente, boot não executado ou endpoint sem comparação não é sucesso.
