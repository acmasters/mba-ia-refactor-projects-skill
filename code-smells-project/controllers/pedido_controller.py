import logging

from models.errors import RegraDeNegocioError
from models.pedido_model import STATUS_VALIDOS

logger = logging.getLogger(__name__)


def _inteiro(valor):
    return isinstance(valor, int) and not isinstance(valor, bool)


def _validar_itens(itens):
    if not isinstance(itens, list):
        return "Itens inválidos"
    for item in itens:
        if not isinstance(item, dict) or not _inteiro(item.get("produto_id")):
            return "Item inválido: produto_id deve ser inteiro"
        if not _inteiro(item.get("quantidade")) or item["quantidade"] <= 0:
            return "Item inválido: quantidade deve ser inteiro positivo"
    return None


class PedidoController:
    def __init__(self, pedidos, usuarios):
        self._pedidos = pedidos
        self._usuarios = usuarios

    def criar(self, dados):
        if not dados or not isinstance(dados, dict):
            return {"erro": "Dados inválidos"}, 400
        usuario_id = dados.get("usuario_id")
        itens = dados.get("itens", [])
        if not usuario_id:
            return {"erro": "Usuario ID é obrigatório"}, 400
        if not itens:
            return {"erro": "Pedido deve ter pelo menos 1 item"}, 400
        if not _inteiro(usuario_id):
            return {"erro": "Usuario ID inválido"}, 400
        erro = _validar_itens(itens)
        if erro:
            return {"erro": erro}, 400
        if not self._usuarios.existe(usuario_id):
            return {"erro": "Usuário não encontrado", "sucesso": False}, 400

        try:
            resultado = self._pedidos.criar(usuario_id, itens)
        except RegraDeNegocioError as erro_regra:
            return {"erro": str(erro_regra), "sucesso": False}, 400

        logger.info("Pedido %s criado para usuario %s", resultado["pedido_id"], usuario_id)
        return {"dados": resultado, "sucesso": True, "mensagem": "Pedido criado com sucesso"}, 201

    def listar_por_usuario(self, usuario_id):
        return {"dados": self._pedidos.listar_por_usuario(usuario_id), "sucesso": True}, 200

    def listar_todos(self):
        return {"dados": self._pedidos.listar_todos(), "sucesso": True}, 200

    def atualizar_status(self, pedido_id, dados):
        novo_status = dados.get("status", "") if isinstance(dados, dict) else ""
        if novo_status not in STATUS_VALIDOS:
            return {"erro": "Status inválido"}, 400
        self._pedidos.atualizar_status(pedido_id, novo_status)
        if novo_status == "aprovado":
            logger.info("Pedido %s aprovado; preparar envio", pedido_id)
        elif novo_status == "cancelado":
            logger.info("Pedido %s cancelado", pedido_id)
        return {"sucesso": True, "mensagem": "Status atualizado"}, 200
