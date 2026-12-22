class AppError extends Error {
  constructor(message, statusCode) {
    super(message);
    this.name = new.target.name;
    this.statusCode = statusCode;
  }
}

class ValidationError extends AppError {
  constructor(message) { super(message, 400); }
}

class PaymentDeclinedError extends AppError {
  constructor() { super('Pagamento recusado', 400); }
}

class UnauthorizedError extends AppError {
  constructor(message) { super(message, 401); }
}

class NotFoundError extends AppError {
  constructor(message) { super(message, 404); }
}

module.exports = { AppError, ValidationError, PaymentDeclinedError, UnauthorizedError, NotFoundError };
