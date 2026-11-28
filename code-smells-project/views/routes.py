from flask import Blueprint, jsonify, request


def _responder(resultado):
    corpo, status = resultado
    return jsonify(corpo), status


def create_blueprint(produtos, usuarios, pedidos, relatorios, admin, health):
    bp = Blueprint("api", __name__)

    @bp.get("/")
    def index():
        return jsonify({
            "mensagem": "Bem-vindo à API da Loja",
            "versao": "1.0.0",
            "endpoints": {
                "produtos": "/produtos",
                "usuarios": "/usuarios",
                "pedidos": "/pedidos",
                "login": "/login",
                "relatorios": "/relatorios/vendas",
                "health": "/health",
            },
        })

    @bp.get("/produtos")
    def listar_produtos():
        return _responder(produtos.listar())

    @bp.get("/produtos/busca")
    def buscar_produtos():
        return _responder(produtos.pesquisar(
            request.args.get("q", ""),
            request.args.get("categoria"),
            request.args.get("preco_min"),
            request.args.get("preco_max"),
        ))

    @bp.get("/produtos/<int:id>")
    def buscar_produto(id):
        return _responder(produtos.buscar(id))

    @bp.post("/produtos")
    def criar_produto():
        return _responder(produtos.criar(request.get_json(silent=True)))

    @bp.put("/produtos/<int:id>")
    def atualizar_produto(id):
        return _responder(produtos.atualizar(id, request.get_json(silent=True)))

    @bp.delete("/produtos/<int:id>")
    def deletar_produto(id):
        return _responder(produtos.deletar(id))

    @bp.get("/usuarios")
    def listar_usuarios():
        return _responder(usuarios.listar())

    @bp.get("/usuarios/<int:id>")
    def buscar_usuario(id):
        return _responder(usuarios.buscar(id))

    @bp.post("/usuarios")
    def criar_usuario():
        return _responder(usuarios.criar(request.get_json(silent=True)))

    @bp.post("/login")
    def login():
        return _responder(usuarios.login(request.get_json(silent=True)))

    @bp.post("/pedidos")
    def criar_pedido():
        return _responder(pedidos.criar(request.get_json(silent=True)))

    @bp.get("/pedidos")
    def listar_todos_pedidos():
        return _responder(pedidos.listar_todos())

    @bp.get("/pedidos/usuario/<int:usuario_id>")
    def listar_pedidos_usuario(usuario_id):
        return _responder(pedidos.listar_por_usuario(usuario_id))

    @bp.put("/pedidos/<int:pedido_id>/status")
    def atualizar_status_pedido(pedido_id):
        return _responder(pedidos.atualizar_status(pedido_id, request.get_json(silent=True)))

    @bp.get("/relatorios/vendas")
    def relatorio_vendas():
        return _responder(relatorios.vendas())

    @bp.post("/admin/reset-db")
    def reset_database():
        return _responder(admin.reset_db(request.headers.get("X-Admin-Token")))

    @bp.get("/health")
    def health_check():
        return _responder(health.check())

    return bp
