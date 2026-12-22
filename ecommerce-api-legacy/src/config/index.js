const env = process.env;

const config = Object.freeze({
  host: env.HOST || '127.0.0.1',
  port: Number(env.PORT || 3000),
  dbPath: env.DB_PATH || ':memory:',
  adminToken: env.ADMIN_TOKEN || null, // null => rotas administrativas respondem 401
});

module.exports = config;
