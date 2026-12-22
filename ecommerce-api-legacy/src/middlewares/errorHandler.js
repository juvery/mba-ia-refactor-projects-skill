const { STATUS_CODES } = require('http');
const { AppError } = require('../errors');

module.exports = (logger) => (err, req, res, next) => {
  if (res.headersSent) return next(err);

  if (err instanceof AppError) return res.status(err.statusCode).json({ error: err.message });

  // Erros 4xx do framework, como JSON malformado: sem detalhes internos na resposta.
  if (err.statusCode >= 400 && err.statusCode < 500) {
    return res.status(err.statusCode).json({ error: STATUS_CODES[err.statusCode] });
  }

  logger.error('request.failed', { method: req.method, path: req.path, message: err.message, stack: err.stack });
  return res.status(500).json({ error: 'Erro interno' });
};
