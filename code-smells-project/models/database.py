import sqlite3
from contextlib import contextmanager

from models.password import hash_senha

_SCHEMA = (
    """
    CREATE TABLE IF NOT EXISTS produtos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT,
        descricao TEXT,
        preco REAL,
        estoque INTEGER,
        categoria TEXT,
        ativo INTEGER DEFAULT 1,
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT,
        email TEXT,
        senha TEXT,
        tipo TEXT DEFAULT 'cliente',
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS pedidos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        usuario_id INTEGER,
        status TEXT DEFAULT 'pendente',
        total REAL,
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS itens_pedido (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        pedido_id INTEGER,
        produto_id INTEGER,
        quantidade INTEGER,
        preco_unitario REAL
    )
    """,
)

_PRODUTOS_SEED = [
    ("Notebook Gamer", "Notebook potente para jogos", 5999.99, 10, "informatica"),
    ("Mouse Wireless", "Mouse sem fio ergonômico", 89.90, 50, "informatica"),
    ("Teclado Mecânico", "Teclado mecânico RGB", 299.90, 30, "informatica"),
    ("Monitor 27''", "Monitor 27 polegadas 144hz", 1899.90, 15, "informatica"),
    ("Headset Gamer", "Headset com microfone", 199.90, 25, "informatica"),
    ("Cadeira Gamer", "Cadeira ergonômica", 1299.90, 8, "moveis"),
    ("Webcam HD", "Webcam 1080p", 249.90, 20, "informatica"),
    ("Hub USB", "Hub USB 3.0 7 portas", 79.90, 40, "informatica"),
    ("SSD 1TB", "SSD NVMe 1TB", 449.90, 35, "informatica"),
    ("Camiseta Dev", "Camiseta estampa código", 59.90, 100, "vestuario"),
]

_USUARIOS_SEED = [
    ("Admin", "admin@loja.com", "admin123", "admin"),
    ("João Silva", "joao@email.com", "123456", "cliente"),
    ("Maria Santos", "maria@email.com", "senha123", "cliente"),
]

_TABELAS_CONTADAS = ("produtos", "usuarios", "pedidos")


class Database:
    """Abre uma conexão SQLite por operação; não mantém estado global."""

    def __init__(self, path):
        self._path = path

    def _conectar(self):
        conexao = sqlite3.connect(self._path, timeout=10, isolation_level=None)
        conexao.row_factory = sqlite3.Row
        return conexao

    @contextmanager
    def connection(self):
        conexao = self._conectar()
        try:
            yield conexao
        finally:
            conexao.close()

    @contextmanager
    def transaction(self):
        with self.connection() as conexao:
            conexao.execute("BEGIN IMMEDIATE")
            try:
                yield conexao
            except BaseException:
                conexao.execute("ROLLBACK")
                raise
            conexao.execute("COMMIT")

    def init_schema(self):
        with self.connection() as conexao:
            for ddl in _SCHEMA:
                conexao.execute(ddl)
        with self.transaction() as conexao:
            if conexao.execute("SELECT COUNT(*) FROM produtos").fetchone()[0] == 0:
                conexao.executemany(
                    "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
                    _PRODUTOS_SEED,
                )
                conexao.executemany(
                    "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
                    [(nome, email, hash_senha(senha), tipo) for nome, email, senha, tipo in _USUARIOS_SEED],
                )

    def reset_data(self):
        with self.transaction() as conexao:
            for tabela in ("itens_pedido", "pedidos", "produtos", "usuarios"):
                conexao.execute(f"DELETE FROM {tabela}")

    def counts(self):
        with self.connection() as conexao:
            return {
                tabela: conexao.execute(f"SELECT COUNT(*) FROM {tabela}").fetchone()[0]
                for tabela in _TABELAS_CONTADAS
            }
