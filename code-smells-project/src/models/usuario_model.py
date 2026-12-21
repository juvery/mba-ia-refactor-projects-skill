from src.errors import ConflictError
from src.models.database import cabe_no_banco, transacao

# A senha fica fora: só listar_credenciais a lê.
CAMPOS_PUBLICOS = ("id", "nome", "email", "tipo", "criado_em")


def _para_dict(linha):
    return {campo: linha[campo] for campo in CAMPOS_PUBLICOS}


class UsuarioModel:
    def __init__(self, get_db):
        self.get_db = get_db

    def listar(self):
        linhas = self.get_db().execute("SELECT * FROM usuarios ORDER BY id").fetchall()
        return [_para_dict(linha) for linha in linhas]

    def buscar_por_id(self, usuario_id):
        if not cabe_no_banco(usuario_id):
            return None
        linha = self.get_db().execute("SELECT * FROM usuarios WHERE id = ?", (usuario_id,)).fetchone()
        return _para_dict(linha) if linha else None

    def listar_credenciais(self, email):
        """Pares (usuário, senha armazenada). Bancos antigos podem ter e-mails repetidos."""
        linhas = self.get_db().execute(
            "SELECT * FROM usuarios WHERE email = ? ORDER BY id", (email,)
        ).fetchall()
        return [(_para_dict(linha), linha["senha"]) for linha in linhas]

    def criar(self, nome, email, senha_hash):
        with transacao(self.get_db()) as db:
            if db.execute("SELECT 1 FROM usuarios WHERE email = ? LIMIT 1", (email,)).fetchone():
                raise ConflictError("Email já cadastrado")
            cursor = db.execute(
                "INSERT INTO usuarios (nome, email, senha) VALUES (?, ?, ?)", (nome, email, senha_hash)
            )
        return cursor.lastrowid

    def atualizar_senha(self, usuario_id, senha_hash):
        with self.get_db() as db:
            db.execute("UPDATE usuarios SET senha = ? WHERE id = ?", (senha_hash, usuario_id))
