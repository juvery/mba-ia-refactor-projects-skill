const crypto = require('crypto');
const { UnauthorizedError } = require('../errors');

module.exports = (adminToken) => (req, res, next) => {
  const sent = Buffer.from((req.get('Authorization') || '').replace(/^Bearer\s+/i, ''));
  const expected = Buffer.from(adminToken || '');
  const valid = expected.length > 0
    && sent.length === expected.length
    && crypto.timingSafeEqual(sent, expected);
  next(valid ? undefined : new UnauthorizedError('Token de administrador ausente ou inválido'));
};
