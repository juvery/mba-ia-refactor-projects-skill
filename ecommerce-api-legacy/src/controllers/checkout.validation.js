const { ValidationError } = require('../errors');

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const CARD_PATTERN = /^\d{13,19}$/;
const ID_PATTERN = /^[1-9]\d*$/;

function parseCheckout({ name, email, password, courseId, card }) {
  if (!name || !email || !courseId || !card) throw new ValidationError('Bad Request');

  if (typeof name !== 'string') throw new ValidationError('usr deve ser texto');
  if (typeof email !== 'string' || !EMAIL_PATTERN.test(email)) throw new ValidationError('eml inválido');
  if (password && typeof password !== 'string') throw new ValidationError('pwd deve ser texto');
  if (!['string', 'number'].includes(typeof courseId) || !ID_PATTERN.test(courseId)) {
    throw new ValidationError('c_id inválido');
  }

  const cardNumber = typeof card === 'string' ? card.replace(/[\s-]/g, '') : '';
  if (!CARD_PATTERN.test(cardNumber)) throw new ValidationError('card inválido');

  return { name, email, password, courseId: Number(courseId), cardNumber };
}

module.exports = { parseCheckout };
