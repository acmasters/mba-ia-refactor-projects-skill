import os
import tempfile
import unittest

from controllers.admin_controller import AdminController
from controllers.pedido_controller import PedidoController
from controllers.produto_controller import ProdutoController
from controllers.relatorio_controller import RelatorioController, calcular_desconto
from controllers.usuario_controller import UsuarioController
from models import password
from models.database import Database
from models.pedido_model import PedidoModel
from models.produto_model import ProdutoModel
from models.usuario_model import UsuarioModel

password.ITERACOES = 1000  # acelera o hash nos testes


class CamadasTestCase(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self.addCleanup(os.remove, self.path)
        self.db = Database(self.path)
        self.db.init_schema()
        self.produto_model = ProdutoModel(self.db)
        self.usuario_model = UsuarioModel(self.db)
        self.pedido_model = PedidoModel(self.db)
        self.produtos = ProdutoController(self.produto_model)
        self.usuarios = UsuarioController(self.usuario_model)
        self.pedidos = PedidoController(self.pedido_model, self.usuario_model)


class ProdutoTests(CamadasTestCase):
    def test_listar_semeia_dez_produtos(self):
        corpo, status = self.produtos.listar()
        self.assertEqual(status, 200)
        self.assertEqual(len(corpo["dados"]), 10)

    def test_sql_injection_na_busca_nao_retorna_tudo(self):
        corpo, status = self.produtos.pesquisar("' OR '1'='1")
        self.assertEqual(status, 200)
        self.assertEqual(corpo["total"], 0)

    def test_busca_por_faixa_de_preco_e_categoria(self):
        corpo, _ = self.produtos.pesquisar("", "informatica", "100", "300")
        nomes = {p["nome"] for p in corpo["dados"]}
        self.assertEqual(nomes, {"Teclado Mecânico", "Headset Gamer", "Webcam HD"})

    def test_preco_invalido_na_busca_retorna_400(self):
        _, status = self.produtos.pesquisar("", None, "abc")
        self.assertEqual(status, 400)

    def test_criar_atualizar_deletar(self):
        corpo, status = self.produtos.criar({"nome": "Livro X", "preco": 10, "estoque": 2, "categoria": "livros"})
        self.assertEqual(status, 201)
        produto_id = corpo["dados"]["id"]
        _, status = self.produtos.atualizar(produto_id, {"nome": "Livro Y", "preco": 12, "estoque": 3})
        self.assertEqual(status, 200)
        self.assertEqual(self.produtos.buscar(produto_id)[0]["dados"]["nome"], "Livro Y")
        self.assertEqual(self.produtos.deletar(produto_id)[1], 200)
        self.assertEqual(self.produtos.buscar(produto_id)[1], 404)

    def test_nome_com_aspas_e_gravado_literalmente(self):
        corpo, _ = self.produtos.criar({"nome": "O'Brien", "preco": 1, "estoque": 1})
        self.assertEqual(self.produtos.buscar(corpo["dados"]["id"])[0]["dados"]["nome"], "O'Brien")

    def test_validacoes(self):
        casos = [
            (None, "Dados inválidos"),
            ({"preco": 1, "estoque": 1}, "Nome é obrigatório"),
            ({"nome": "ab", "preco": "x", "estoque": 1}, "Preço deve ser numérico"),
            ({"nome": "ab", "preco": -1, "estoque": 1}, "Preço não pode ser negativo"),
            ({"nome": "a", "preco": 1, "estoque": 1}, "Nome muito curto"),
            ({"nome": "ab", "preco": 1, "estoque": 1, "categoria": "x"}, None),
        ]
        for dados, mensagem in casos:
            corpo, status = self.produtos.criar(dados)
            self.assertEqual(status, 400, dados)
            if mensagem:
                self.assertEqual(corpo["erro"], mensagem)


class UsuarioTests(CamadasTestCase):
    def test_respostas_nao_expoem_senha(self):
        self.assertNotIn("senha", self.usuarios.listar()[0]["dados"][0])
        self.assertNotIn("senha", self.usuarios.buscar(1)[0]["dados"])

    def test_senhas_sao_armazenadas_com_hash(self):
        with self.db.connection() as conexao:
            senhas = [r["senha"] for r in conexao.execute("SELECT senha FROM usuarios")]
        self.assertTrue(all(s.startswith("pbkdf2_sha256$") for s in senhas))

    def test_login_valido_invalido_e_injecao(self):
        corpo, status = self.usuarios.login({"email": "admin@loja.com", "senha": "admin123"})
        self.assertEqual((status, corpo["dados"]["tipo"]), (200, "admin"))
        self.assertEqual(self.usuarios.login({"email": "admin@loja.com", "senha": "errada"})[1], 401)
        self.assertEqual(self.usuarios.login({"email": "x' OR '1'='1", "senha": "x' OR '1'='1"})[1], 401)
        self.assertEqual(self.usuarios.login(None)[1], 400)

    def test_usuario_legado_em_texto_puro_e_migrado_no_login(self):
        with self.db.connection() as conexao:
            conexao.execute("UPDATE usuarios SET senha = 'legado' WHERE id = 2")
        self.assertEqual(self.usuarios.login({"email": "joao@email.com", "senha": "legado"})[1], 200)
        with self.db.connection() as conexao:
            armazenada = conexao.execute("SELECT senha FROM usuarios WHERE id = 2").fetchone()[0]
        self.assertTrue(armazenada.startswith("pbkdf2_sha256$"))
        self.assertEqual(self.usuarios.login({"email": "joao@email.com", "senha": "legado"})[1], 200)

    def test_criar_usuario_e_logar(self):
        corpo, status = self.usuarios.criar({"nome": "Ana", "email": "ana@x.com", "senha": "s3nha"})
        self.assertEqual(status, 201)
        self.assertEqual(self.usuarios.login({"email": "ana@x.com", "senha": "s3nha"})[1], 200)


class PedidoTests(CamadasTestCase):
    def test_criar_pedido_baixa_estoque_e_lista_itens(self):
        corpo, status = self.pedidos.criar({"usuario_id": 2, "itens": [{"produto_id": 2, "quantidade": 3}]})
        self.assertEqual(status, 201)
        self.assertAlmostEqual(corpo["dados"]["total"], 89.90 * 3)
        self.assertEqual(self.produtos.buscar(2)[0]["dados"]["estoque"], 47)
        pedido = self.pedidos.listar_por_usuario(2)[0]["dados"][0]
        self.assertEqual(pedido["itens"][0]["produto_nome"], "Mouse Wireless")

    def test_estoque_insuficiente_nao_grava_nada(self):
        corpo, status = self.pedidos.criar({"usuario_id": 2, "itens": [
            {"produto_id": 2, "quantidade": 1}, {"produto_id": 6, "quantidade": 99}]})
        self.assertEqual((status, corpo["erro"]), (400, "Estoque insuficiente para Cadeira Gamer"))
        self.assertEqual(self.pedidos.listar_todos()[0]["dados"], [])
        self.assertEqual(self.produtos.buscar(2)[0]["dados"]["estoque"], 50)

    def test_mesmo_produto_repetido_nao_estoura_estoque(self):
        itens = [{"produto_id": 6, "quantidade": 5}, {"produto_id": 6, "quantidade": 5}]
        self.assertEqual(self.pedidos.criar({"usuario_id": 2, "itens": itens})[1], 400)

    def test_validacoes_do_pedido(self):
        self.assertEqual(self.pedidos.criar({"usuario_id": 999, "itens": [{"produto_id": 1, "quantidade": 1}]})[1], 400)
        self.assertEqual(self.pedidos.criar({"usuario_id": 2, "itens": [{"produto_id": 1, "quantidade": -1}]})[1], 400)
        self.assertEqual(self.pedidos.criar({"usuario_id": 2, "itens": [{"produto_id": 999, "quantidade": 1}]})[0]["erro"],
                         "Produto 999 não encontrado")

    def test_status_e_relatorio(self):
        corpo, _ = self.pedidos.criar({"usuario_id": 2, "itens": [{"produto_id": 1, "quantidade": 1}]})
        pedido_id = corpo["dados"]["pedido_id"]
        self.assertEqual(self.pedidos.atualizar_status(pedido_id, {"status": "xyz"})[1], 400)
        self.assertEqual(self.pedidos.atualizar_status(pedido_id, {"status": "aprovado"})[1], 200)
        relatorio = RelatorioController(self.pedido_model).vendas()[0]["dados"]
        self.assertEqual(relatorio["pedidos_aprovados"], 1)
        self.assertEqual(relatorio["desconto_aplicavel"], round(5999.99 * 0.05, 2))

    def test_faixas_de_desconto(self):
        self.assertEqual(calcular_desconto(1000), 0)
        self.assertAlmostEqual(calcular_desconto(1001), 1001 * 0.02)
        self.assertAlmostEqual(calcular_desconto(20000), 2000)


class AdminTests(CamadasTestCase):
    def test_reset_exige_token_configurado_e_correto(self):
        self.assertEqual(AdminController(self.db, "").reset_db("qualquer")[1], 403)
        admin = AdminController(self.db, "segredo")
        self.assertEqual(admin.reset_db(None)[1], 403)
        self.assertEqual(admin.reset_db("errado")[1], 403)
        self.assertEqual(self.db.counts()["produtos"], 10)
        self.assertEqual(admin.reset_db("segredo")[1], 200)
        self.assertEqual(self.db.counts(), {"produtos": 0, "usuarios": 0, "pedidos": 0})


if __name__ == "__main__":
    unittest.main()
