import logging

logger = logging.getLogger(__name__)


def _texto(dados, campo):
    valor = dados.get(campo, "")
    return valor if isinstance(valor, str) else ""


class UsuarioController:
    def __init__(self, usuarios):
        self._usuarios = usuarios

    def listar(self):
        return {"dados": self._usuarios.listar(), "sucesso": True}, 200

    def buscar(self, usuario_id):
        usuario = self._usuarios.buscar_por_id(usuario_id)
        if usuario:
            return {"dados": usuario, "sucesso": True}, 200
        return {"erro": "Usuário não encontrado"}, 404

    def criar(self, dados):
        if not dados or not isinstance(dados, dict):
            return {"erro": "Dados inválidos"}, 400
        nome, email, senha = (_texto(dados, campo) for campo in ("nome", "email", "senha"))
        if not nome or not email or not senha:
            return {"erro": "Nome, email e senha são obrigatórios"}, 400
        usuario_id = self._usuarios.criar(nome, email, senha)
        logger.info("Usuário criado (id=%s)", usuario_id)
        return {"dados": {"id": usuario_id}, "sucesso": True}, 201

    def login(self, dados):
        dados = dados if isinstance(dados, dict) else {}
        email, senha = _texto(dados, "email"), _texto(dados, "senha")
        if not email or not senha:
            return {"erro": "Email e senha são obrigatórios"}, 400
        usuario = self._usuarios.autenticar(email, senha)
        if usuario:
            logger.info("Login bem-sucedido (id=%s)", usuario["id"])
            return {"dados": usuario, "sucesso": True, "mensagem": "Login OK"}, 200
        logger.info("Login falhou")
        return {"erro": "Email ou senha inválidos", "sucesso": False}, 401
