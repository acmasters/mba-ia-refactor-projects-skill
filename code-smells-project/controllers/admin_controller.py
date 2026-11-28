import hmac
import logging

logger = logging.getLogger(__name__)


class AdminController:
    def __init__(self, db, admin_token):
        self._db = db
        self._admin_token = admin_token

    def reset_db(self, token_recebido):
        if not self._admin_token:
            return {"erro": "Operação administrativa desabilitada", "sucesso": False}, 403
        if not hmac.compare_digest((token_recebido or "").encode(), self._admin_token.encode()):
            return {"erro": "Não autorizado", "sucesso": False}, 403
        self._db.reset_data()
        logger.warning("Banco de dados resetado via endpoint administrativo")
        return {"mensagem": "Banco de dados resetado", "sucesso": True}, 200
