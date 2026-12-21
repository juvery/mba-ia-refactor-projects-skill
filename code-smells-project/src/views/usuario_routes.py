from flask import Blueprint, jsonify, request


def criar_blueprint(controller):
    bp = Blueprint("usuarios", __name__)

    @bp.get("/usuarios")
    def listar_usuarios():
        return jsonify({"dados": controller.listar(), "sucesso": True})

    @bp.get("/usuarios/<int:usuario_id>")
    def buscar_usuario(usuario_id):
        return jsonify({"dados": controller.buscar_por_id(usuario_id), "sucesso": True})

    @bp.post("/usuarios")
    def criar_usuario():
        usuario_id = controller.criar(request.get_json(silent=True))
        return jsonify({"dados": {"id": usuario_id}, "sucesso": True}), 201

    @bp.post("/login")
    def login():
        usuario = controller.autenticar(request.get_json(silent=True))
        return jsonify({"dados": usuario, "sucesso": True, "mensagem": "Login OK"})

    return bp
