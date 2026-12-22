const LEVELS = { debug: 10, info: 20, warn: 30, error: 40 };
const minLevel = LEVELS[process.env.LOG_LEVEL] ?? LEVELS.info;

const log = (level) => (msg, data = {}) => {
  if (LEVELS[level] < minLevel) return;
  const line = JSON.stringify({ ts: new Date().toISOString(), level, msg, ...data });
  (level === 'error' ? console.error : console.log)(line);
};

module.exports = { debug: log('debug'), info: log('info'), warn: log('warn'), error: log('error') };
