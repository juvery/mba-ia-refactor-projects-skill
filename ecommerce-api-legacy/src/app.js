const config = require('./config');
const logger = require('./config/logger');
const { createApp } = require('./container');

async function main() {
  const { app } = await createApp({ config, logger });
  const server = app.listen(config.port, config.host, () => {
    logger.info('server.started', { host: config.host, port: config.port });
  });
  server.on('error', fail);
}

function fail(err) {
  logger.error('server.failed', { message: err.message, stack: err.stack });
  process.exit(1);
}

main().catch(fail);
