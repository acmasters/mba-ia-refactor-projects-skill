const { PAYMENT_STATUS } = require('../models/paymentModel');

// Prefixo de cartão aprovado pelo gateway simulado.
const APPROVED_CARD_PREFIX = '4';

/** Gateway de pagamento simulado; nunca registra o número completo do cartão. */
class PaymentGateway {
    constructor(logger) {
        this._logger = logger;
    }

    async charge({ cardNumber, amount }) {
        this._logger.info('Processando pagamento', { cartao: `****${cardNumber.slice(-4)}`, valor: amount });
        const status = cardNumber.startsWith(APPROVED_CARD_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
        return { status };
    }
}

module.exports = { PaymentGateway };
