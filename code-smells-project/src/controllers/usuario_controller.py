import logging

from src.controllers.validation import como_objeto, exigir_email, exigir_objeto, exigir_texto
from src.errors import NotFoundError, UnauthorizedError, ValidationError
from src.security import conferir_senha, gerar_hash, senha_em_texto_puro

logger = logging.getLogger(__name__)

CAMPOS_LOGIN = ("id", "nome", "email", "tipo")


class UsuarioController:
    def __init__(self, usuarios):
        self.usuarios = usuarios

    def listar(self):
        return self.usuarios.listar()

    def buscar_por_id(self, usuario_id):
        usuario = self.usuarios.buscar_por_id(usuario_id)
        if usuario is None:
            raise NotFoundError("Usuário não encontrado")
        return usuario

    def criar(self, dados):
        exigir_objeto(dados)
        nome, email, senha = (dados.get(campo, "") for campo in ("nome", "email", "senha"))
        if not nome or not email or not senha:
            raise ValidationError("Nome, email e senha são obrigatórios")
        exigir_texto(nome, "Nome")
        exigir_email(email)
        exigir_texto(senha, "Senha")

        usuario_id = self.usuarios.criar(nome, email, gerar_hash(senha))
        logger.info("Usuário criado: id=%s", usuario_id)
        return usuario_id

    def autenticar(self, dados):
        dados = como_objeto(dados)
        email, senha = dados.get("email", ""), dados.get("senha", "")
        if not email or not senha:
            raise ValidationError("Email e senha são obrigatórios")
        exigir_texto(email, "Email")
        exigir_texto(senha, "Senha")

        for usuario, armazenada in self.usuarios.listar_credenciais(email):
            if conferir_senha(armazenada, senha):
                if senha_em_texto_puro(armazenada):
                    self.usuarios.atualizar_senha(usuario["id"], gerar_hash(senha))
                    logger.info("Senha antiga convertida para hash: usuario_id=%s", usuario["id"])
                logger.info("Login bem-sucedido: usuario_id=%s", usuario["id"])
                return {campo: usuario[campo] for campo in CAMPOS_LOGIN}

        logger.warning("Login falhou")
        raise UnauthorizedError("Email ou senha inválidos")
