import importlib.util
import os
import tempfile
import unittest
from dataclasses import replace

from models import password

password.ITERACOES = 1000

FLASK_DISPONIVEL = importlib.util.find_spec("flask") is not None and importlib.util.find_spec("flask_cors") is not None


@unittest.skipUnless(FLASK_DISPONIVEL, "Flask/flask-cors não instalados")
class HttpTests(unittest.TestCase):
    def setUp(self):
        from app import create_app
        from config.settings import load_settings

        fd, self.path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self.addCleanup(os.remove, self.path)
        settings = replace(load_settings({}), db_path=self.path, admin_token="tok")
        self.client = create_app(settings).test_client()

    def test_endpoints_principais(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(len(self.client.get("/produtos").get_json()["dados"]), 10)
        self.assertEqual(self.client.get("/produtos/1").status_code, 200)
        self.assertEqual(self.client.get("/produtos/9999").status_code, 404)
        self.assertEqual(self.client.get("/produtos/busca?q=mouse").get_json()["total"], 1)
        self.assertEqual(self.client.get("/usuarios").status_code, 200)
        self.assertEqual(self.client.get("/pedidos").status_code, 200)
        self.assertEqual(self.client.get("/relatorios/vendas").status_code, 200)

    def test_health_nao_expoe_segredos(self):
        corpo = self.client.get("/health").get_json()
        self.assertEqual(corpo["status"], "ok")
        for campo in ("secret_key", "debug", "db_path"):
            self.assertNotIn(campo, corpo)

    def test_fluxo_de_pedido_e_login(self):
        resposta = self.client.post("/login", json={"email": "admin@loja.com", "senha": "admin123"})
        self.assertEqual(resposta.status_code, 200)
        resposta = self.client.post("/pedidos", json={"usuario_id": 2, "itens": [{"produto_id": 1, "quantidade": 1}]})
        self.assertEqual(resposta.status_code, 201)
        resposta = self.client.put("/pedidos/1/status", json={"status": "enviado"})
        self.assertEqual(resposta.status_code, 200)

    def test_corpo_nao_json_retorna_400_em_vez_de_500(self):
        self.assertEqual(self.client.post("/produtos", data="x").status_code, 400)

    def test_endpoints_administrativos(self):
        self.assertEqual(self.client.post("/admin/query", json={"sql": "SELECT 1"}).status_code, 404)
        self.assertEqual(self.client.post("/admin/reset-db").status_code, 403)
        self.assertEqual(self.client.post("/admin/reset-db", headers={"X-Admin-Token": "tok"}).status_code, 200)


if __name__ == "__main__":
    unittest.main()
