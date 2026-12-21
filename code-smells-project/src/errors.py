"""Erros de domínio, convertidos em resposta HTTP pelo handler central."""


class AppError(Exception):
    status = 400

    def __init__(self, mensagem):
        super().__init__(mensagem)
        self.mensagem = mensagem


class ValidationError(AppError):
    status = 400


class UnauthorizedError(AppError):
    status = 401


class NotFoundError(AppError):
    status = 404


class ConflictError(AppError):
    status = 409
