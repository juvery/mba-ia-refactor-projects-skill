const { NotFoundError, PaymentDeclinedError } = require('../errors');
const { PAYMENT_STATUS } = require('../models/paymentStatus');
const { parseCheckout } = require('./checkout.validation');

class CheckoutController {
  constructor({ db, users, courses, enrollments, payments, auditLogs, paymentGateway }) {
    Object.assign(this, { db, users, courses, enrollments, payments, auditLogs, paymentGateway });
  }

  async checkout(input) {
    const { name, email, password, courseId, cardNumber } = parseCheckout(input);

    const course = await this.courses.findActiveById(courseId);
    if (!course) throw new NotFoundError('Curso não encontrado');

    // Decide o pagamento antes de gravar: cartão recusado não deixa usuário no banco.
    const status = this.paymentGateway.authorize(cardNumber);
    if (status !== PAYMENT_STATUS.PAID) throw new PaymentDeclinedError();

    return this.db.transaction(async () => {
      const user = await this.users.findByEmail(email);
      const userId = user ? user.id : await this.users.create({ name, email, password });
      const enrollmentId = await this.enrollments.create(userId, course.id);
      await this.payments.create({ enrollmentId, amount: course.price, status });
      await this.auditLogs.record(`Checkout curso ${course.id} por ${userId}`);
      return enrollmentId;
    });
  }
}

module.exports = CheckoutController;
