// O Express 4 não captura a rejeição de handlers async: encaminha ao middleware de erro.
module.exports = (handler) => (req, res, next) =>
  Promise.resolve(handler(req, res, next)).catch(next);
