CATEGORIAS_VALIDAS = ("informatica", "moveis", "vestuario", "geral", "eletronicos", "livros")

_COLUNAS = "id, nome, descricao, preco, estoque, categoria, ativo, criado_em"


class ProdutoModel:
    def __init__(self, db):
        self._db = db

    def listar(self):
        with self._db.connection() as conexao:
            return [dict(r) for r in conexao.execute(f"SELECT {_COLUNAS} FROM produtos ORDER BY id")]

    def buscar_por_id(self, produto_id):
        with self._db.connection() as conexao:
            linha = conexao.execute(f"SELECT {_COLUNAS} FROM produtos WHERE id = ?", (produto_id,)).fetchone()
        return dict(linha) if linha else None

    def criar(self, nome, descricao, preco, estoque, categoria):
        with self._db.connection() as conexao:
            cursor = conexao.execute(
                "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
                (nome, descricao, preco, estoque, categoria),
            )
            return cursor.lastrowid

    def atualizar(self, produto_id, nome, descricao, preco, estoque, categoria):
        with self._db.connection() as conexao:
            conexao.execute(
                "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? WHERE id = ?",
                (nome, descricao, preco, estoque, categoria, produto_id),
            )
        return True

    def deletar(self, produto_id):
        with self._db.connection() as conexao:
            conexao.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))
        return True

    def pesquisar(self, termo, categoria=None, preco_min=None, preco_max=None):
        query = f"SELECT {_COLUNAS} FROM produtos WHERE 1=1"
        params = []
        if termo:
            query += " AND (nome LIKE ? OR descricao LIKE ?)"
            params += [f"%{termo}%", f"%{termo}%"]
        if categoria:
            query += " AND categoria = ?"
            params.append(categoria)
        if preco_min is not None:
            query += " AND preco >= ?"
            params.append(preco_min)
        if preco_max is not None:
            query += " AND preco <= ?"
            params.append(preco_max)
        with self._db.connection() as conexao:
            return [dict(r) for r in conexao.execute(query + " ORDER BY id", params)]
