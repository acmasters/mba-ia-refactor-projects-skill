class ApiError(Exception):
    """Erro esperado de uma requisição; o handler central converte em JSON."""

    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status
