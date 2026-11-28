function createErrorHandler(logger) {
    // O Express identifica o handler de erro pela assinatura com 4 argumentos.
    // eslint-disable-next-line no-unused-vars
    return (err, req, res, next) => {
        if (err.type === 'entity.parse.failed') {
            return res.status(400).json({ erro: 'JSON inválido' });
        }
        logger.error('Erro não tratado', { mensagem: err.message });
        return res.status(500).json({ erro: 'Erro interno do servidor' });
    };
}

module.exports = { createErrorHandler };
