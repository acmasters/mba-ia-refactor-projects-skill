from models.errors import RegraDeNegocioError

STATUS_VALIDOS = ("pendente", "aprovado", "enviado", "entregue", "cancelado")


class PedidoModel:
    def __init__(self, db):
        self._db = db

    def criar(self, usuario_id, itens):
        with self._db.transaction() as conexao:
            produtos = {}
            requisitado = {}
            total = 0
            for item in itens:
                produto_id = item["produto_id"]
                if produto_id not in produtos:
                    produto = conexao.execute(
                        "SELECT id, nome, preco, estoque FROM produtos WHERE id = ?", (produto_id,)
                    ).fetchone()
                    if produto is None:
                        raise RegraDeNegocioError(f"Produto {produto_id} não encontrado")
                    produtos[produto_id] = produto
                produto = produtos[produto_id]
                requisitado[produto_id] = requisitado.get(produto_id, 0) + item["quantidade"]
                if produto["estoque"] < requisitado[produto_id]:
                    raise RegraDeNegocioError(f"Estoque insuficiente para {produto['nome']}")
                total += produto["preco"] * item["quantidade"]

            pedido_id = conexao.execute(
                "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, 'pendente', ?)",
                (usuario_id, total),
            ).lastrowid
            for item in itens:
                produto = produtos[item["produto_id"]]
                conexao.execute(
                    "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) "
                    "VALUES (?, ?, ?, ?)",
                    (pedido_id, item["produto_id"], item["quantidade"], produto["preco"]),
                )
                conexao.execute(
                    "UPDATE produtos SET estoque = estoque - ? WHERE id = ?",
                    (item["quantidade"], item["produto_id"]),
                )
        return {"pedido_id": pedido_id, "total": total}

    def listar_por_usuario(self, usuario_id):
        with self._db.connection() as conexao:
            linhas = conexao.execute(
                "SELECT * FROM pedidos WHERE usuario_id = ? ORDER BY id", (usuario_id,)
            ).fetchall()
            return self._com_itens(conexao, linhas)

    def listar_todos(self):
        with self._db.connection() as conexao:
            linhas = conexao.execute("SELECT * FROM pedidos ORDER BY id").fetchall()
            return self._com_itens(conexao, linhas)

    def atualizar_status(self, pedido_id, novo_status):
        with self._db.connection() as conexao:
            conexao.execute("UPDATE pedidos SET status = ? WHERE id = ?", (novo_status, pedido_id))
        return True

    def resumo_vendas(self):
        with self._db.connection() as conexao:
            linha = conexao.execute(
                "SELECT COUNT(*) AS total_pedidos, "
                "COALESCE(SUM(total), 0) AS faturamento, "
                "COALESCE(SUM(status = 'pendente'), 0) AS pendentes, "
                "COALESCE(SUM(status = 'aprovado'), 0) AS aprovados, "
                "COALESCE(SUM(status = 'cancelado'), 0) AS cancelados "
                "FROM pedidos"
            ).fetchone()
        return dict(linha)

    @staticmethod
    def _com_itens(conexao, pedidos):
        resultado = []
        por_id = {}
        for linha in pedidos:
            pedido = {
                "id": linha["id"],
                "usuario_id": linha["usuario_id"],
                "status": linha["status"],
                "total": linha["total"],
                "criado_em": linha["criado_em"],
                "itens": [],
            }
            por_id[pedido["id"]] = pedido
            resultado.append(pedido)
        if not por_id:
            return resultado

        marcadores = ",".join("?" * len(por_id))
        itens = conexao.execute(
            "SELECT i.pedido_id, i.produto_id, p.nome AS produto_nome, i.quantidade, i.preco_unitario "
            "FROM itens_pedido i LEFT JOIN produtos p ON p.id = i.produto_id "
            f"WHERE i.pedido_id IN ({marcadores}) ORDER BY i.id",
            list(por_id),
        )
        for item in itens:
            por_id[item["pedido_id"]]["itens"].append({
                "produto_id": item["produto_id"],
                "produto_nome": item["produto_nome"] if item["produto_nome"] is not None else "Desconhecido",
                "quantidade": item["quantidade"],
                "preco_unitario": item["preco_unitario"],
            })
        return resultado
