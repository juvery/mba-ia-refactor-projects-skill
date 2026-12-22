const { PAYMENT_STATUS } = require('../models/paymentStatus');

// Gateway simulado, como no código original: aprova só cartões com este prefixo.
const APPROVED_CARD_PREFIX = '4';

class PaymentGateway {
  constructor(logger) { this.logger = logger; }

  authorize(cardNumber) {
    const status = cardNumber.startsWith(APPROVED_CARD_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
    this.logger.info('payment.authorized', { cardLast4: cardNumber.slice(-4), status });
    return status;
  }
}

module.exports = PaymentGateway;
