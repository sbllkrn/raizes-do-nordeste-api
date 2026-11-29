class DomainError(Exception):
    def __init__(
        self,
        error: str,
        message: str,
        status_code: int = 400,
        details: list[dict] | None = None,
    ):
        self.error = error
        self.message = message
        self.status_code = status_code
        self.details = details or []
        super().__init__(message)


class UnauthorizedError(DomainError):
    def __init__(self, message: str = "Credenciais ou token JWT inválidos."):
        super().__init__("NAO_AUTORIZADO", message, status_code=401)


class ForbiddenError(DomainError):
    def __init__(self, message: str = "Acesso negado para o perfil ou unidade."):
        super().__init__("ACESSO_NEGADO", message, status_code=403)


class NotFoundError(DomainError):
    def __init__(self, message: str = "Recurso não encontrado."):
        super().__init__("RECURSO_NAO_ENCONTRADO", message, status_code=404)


class ConflictError(DomainError):
    def __init__(
        self,
        error: str,
        message: str,
        details: list[dict] | None = None,
    ):
        super().__init__(error, message, status_code=409, details=details)


class GatewayUnavailableError(DomainError):
    def __init__(self, message: str = "Gateway de pagamento indisponível no momento."):
        super().__init__("GATEWAY_INDISPONIVEL", message, status_code=503)