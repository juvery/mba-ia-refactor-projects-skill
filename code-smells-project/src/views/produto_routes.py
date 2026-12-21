from flask import Blueprint, jsonify, request


def criar_blueprint(controller):
    bp = Blueprint("produtos", __name__)

    @bp.get("/produtos")
    def listar_produtos():
        return jsonify({"dados": controller.listar(), "sucesso": True})

    @bp.get("/produtos/busca")
    def buscar_produtos():
        resultados = controller.buscar(
            request.args.get("q", ""),
            request.args.get("categoria"),
            request.args.get("preco_min"),
            request.args.get("preco_max"),
        )
        return jsonify({"dados": resultados, "total": len(resultados), "sucesso": True})

    @bp.get("/produtos/<int:produto_id>")
    def buscar_produto(produto_id):
        return jsonify({"dados": controller.buscar_por_id(produto_id), "sucesso": True})

    @bp.post("/produtos")
    def criar_produto():
        produto_id = controller.criar(request.get_json(silent=True))
        return jsonify({"dados": {"id": produto_id}, "sucesso": True, "mensagem": "Produto criado"}), 201

    @bp.put("/produtos/<int:produto_id>")
    def atualizar_produto(produto_id):
        controller.atualizar(produto_id, request.get_json(silent=True))
        return jsonify({"sucesso": True, "mensagem": "Produto atualizado"})

    @bp.delete("/produtos/<int:produto_id>")
    def deletar_produto(produto_id):
        controller.deletar(produto_id)
        return jsonify({"sucesso": True, "mensagem": "Produto deletado"})

    return bp
