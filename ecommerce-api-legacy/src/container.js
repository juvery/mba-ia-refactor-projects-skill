const express = require('express');
const { createDatabase } = require('./models/database');
const UserModel = require('./models/user.model');
const CourseModel = require('./models/course.model');
const EnrollmentModel = require('./models/enrollment.model');
const PaymentModel = require('./models/payment.model');
const AuditLogModel = require('./models/auditLog.model');
const PaymentGateway = require('./services/paymentGateway.service');
const CheckoutController = require('./controllers/checkout.controller');
const ReportController = require('./controllers/report.controller');
const UserController = require('./controllers/user.controller');
const checkoutRoutes = require('./routes/checkout.routes');
const reportRoutes = require('./routes/report.routes');
const userRoutes = require('./routes/user.routes');
const adminAuth = require('./middlewares/adminAuth');
const errorHandler = require('./middlewares/errorHandler');
const { NotFoundError } = require('./errors');

// Composition root: único lugar que cria as dependências concretas e as liga.
async function createApp({ config, logger }) {
  const db = await createDatabase(config.dbPath);

  const users = new UserModel(db);
  const courses = new CourseModel(db);
  const enrollments = new EnrollmentModel(db);
  const payments = new PaymentModel(db);
  const auditLogs = new AuditLogModel(db);
  const paymentGateway = new PaymentGateway(logger);

  if (!config.adminToken) logger.warn('admin.disabled', { reason: 'ADMIN_TOKEN não definido; rotas administrativas respondem 401' });
  const requireAdmin = adminAuth(config.adminToken);

  const app = express();
  app.use(express.json());
  app.use(checkoutRoutes(new CheckoutController({ db, users, courses, enrollments, payments, auditLogs, paymentGateway })));
  app.use(reportRoutes(new ReportController({ enrollments }), requireAdmin));
  app.use(userRoutes(new UserController({ db, users, enrollments, payments }), requireAdmin));
  app.use((req, res, next) => next(new NotFoundError('Rota não encontrada')));
  app.use(errorHandler(logger));

  return { app, db };
}

module.exports = { createApp };
