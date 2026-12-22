const crypto = require('crypto');
const { promisify } = require('util');

const scrypt = promisify(crypto.scrypt);
const SALT_BYTES = 16;
const KEY_BYTES = 64;

async function hashPassword(plain) {
  const salt = crypto.randomBytes(SALT_BYTES).toString('hex');
  const key = await scrypt(plain, salt, KEY_BYTES);
  return `scrypt$${salt}$${key.toString('hex')}`;
}

// Para contas criadas sem senha: ninguém conhece o valor, então ela não serve para autenticar.
const randomPassword = () => crypto.randomBytes(32).toString('hex');

module.exports = { hashPassword, randomPassword };
