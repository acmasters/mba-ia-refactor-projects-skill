import logging
from numbers import Real

from models.produto_model import CATEGORIAS_VALIDAS

logger = logging.getLogger(__name__)

NOME_MIN = 2
NOME_MAX = 200


def _numero(valor):
    return isinstance(valor, Real) and not isinstance(valor, bool)


def _validar_produto(dados):
    """Retorna (valores, None) ou (None, mensagem de erro)."""
    if not dados or not isinstance(dados, dict):
        return None, "Dados inválidos"
    for campo, mensagem in (
        ("nome", "Nome é obrigatório"),
        ("preco", "Preço é obrigatório"),
        ("estoque", "Estoque é obrigatório"),
    ):
        if campo not in dados:
            return None, mensagem

    nome = dados["nome"]
    descricao = dados.get("descricao", "")
    preco = dados["preco"]
    estoque = dados["estoque"]
    categoria = dados.get("categoria", "geral")

    if not isinstance(nome, str):
        return None, "Nome deve ser texto"
    if not isinstance(descricao, str):
        return None, "Descrição deve ser texto"
    if not _numero(preco):
        return None, "Preço deve ser numérico"
    if not _numero(estoque):
        return None, "Estoque deve ser numérico"
    if preco < 0:
        return None, "Preço não pode ser negativo"
    if estoque < 0:
        return None, "Estoque não pode ser negativo"
    if len(nome) < NOME_MIN:
        return None, "Nome muito curto"
    if len(nome) > NOME_MAX:
        return None, "Nome muito longo"
    if categoria not in CATEGORIAS_VALIDAS:
        return None, "Categoria inválida. Válidas: " + str(list(CATEGORIAS_VALIDAS))
    return (nome, descricao, preco, estoque, categoria), None


def _parse_preco(valor):
    if valor in (None, ""):
        return None
    return float(valor)


class ProdutoController:
    def __init__(self, produtos):
        self._produtos = produtos

    def listar(self):
        produtos = self._produtos.listar()
        logger.info("Listando %d produtos", len(produtos))
        return {"dados": produtos, "sucesso": True}, 200

    def buscar(self, produto_id):
        produto = self._produtos.buscar_por_id(produto_id)
        if produto:
            return {"dados": produto, "sucesso": True}, 200
        return {"erro": "Produto não encontrado", "sucesso": False}, 404

    def criar(self, dados):
        valores, erro = _validar_produto(dados)
        if erro:
            return {"erro": erro}, 400
        produto_id = self._produtos.criar(*valores)
        logger.info("Produto criado com ID: %s", produto_id)
        return {"dados": {"id": produto_id}, "sucesso": True, "mensagem": "Produto criado"}, 201

    def atualizar(self, produto_id, dados):
        if not self._produtos.buscar_por_id(produto_id):
            return {"erro": "Produto não encontrado"}, 404
        valores, erro = _validar_produto(dados)
        if erro:
            return {"erro": erro}, 400
        self._produtos.atualizar(produto_id, *valores)
        return {"sucesso": True, "mensagem": "Produto atualizado"}, 200

    def deletar(self, produto_id):
        if not self._produtos.buscar_por_id(produto_id):
            return {"erro": "Produto não encontrado"}, 404
        self._produtos.deletar(produto_id)
        logger.info("Produto %s deletado", produto_id)
        return {"sucesso": True, "mensagem": "Produto deletado"}, 200

    def pesquisar(self, termo="", categoria=None, preco_min=None, preco_max=None):
        try:
            preco_min = _parse_preco(preco_min)
            preco_max = _parse_preco(preco_max)
        except ValueError:
            return {"erro": "Parâmetros de preço inválidos"}, 400
        resultados = self._produtos.pesquisar(termo, categoria, preco_min, preco_max)
        return {"dados": resultados, "total": len(resultados), "sucesso": True}, 200
