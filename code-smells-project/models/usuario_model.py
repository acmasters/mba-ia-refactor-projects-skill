from models.password import esta_com_hash, hash_senha, verificar_senha

_COLUNAS_PUBLICAS = "id, nome, email, tipo, criado_em"


class UsuarioModel:
    def __init__(self, db):
        self._db = db

    def listar(self):
        with self._db.connection() as conexao:
            return [dict(r) for r in conexao.execute(f"SELECT {_COLUNAS_PUBLICAS} FROM usuarios ORDER BY id")]

    def buscar_por_id(self, usuario_id):
        with self._db.connection() as conexao:
            linha = conexao.execute(
                f"SELECT {_COLUNAS_PUBLICAS} FROM usuarios WHERE id = ?", (usuario_id,)
            ).fetchone()
        return dict(linha) if linha else None

    def existe(self, usuario_id):
        return self.buscar_por_id(usuario_id) is not None

    def criar(self, nome, email, senha, tipo="cliente"):
        with self._db.connection() as conexao:
            cursor = conexao.execute(
                "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
                (nome, email, hash_senha(senha), tipo),
            )
            return cursor.lastrowid

    def autenticar(self, email, senha):
        with self._db.connection() as conexao:
            candidatos = conexao.execute(
                "SELECT id, nome, email, tipo, senha FROM usuarios WHERE email = ? ORDER BY id", (email,)
            ).fetchall()
            for usuario in candidatos:
                if not verificar_senha(senha, usuario["senha"]):
                    continue
                if not esta_com_hash(usuario["senha"]):
                    conexao.execute(
                        "UPDATE usuarios SET senha = ? WHERE id = ?", (hash_senha(senha), usuario["id"])
                    )
                return {chave: usuario[chave] for chave in ("id", "nome", "email", "tipo")}
        return None
