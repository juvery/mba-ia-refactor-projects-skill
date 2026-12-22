const { hashPassword, randomPassword } = require('./password');

class UserModel {
  constructor(db) { this.db = db; }

  findByEmail(email) {
    return this.db.get('SELECT id FROM users WHERE email = ?', [email]);
  }

  async create({ name, email, password }) {
    const passwordHash = await hashPassword(password || randomPassword());
    const { lastID } = await this.db.run('INSERT INTO users (name, email, pass) VALUES (?, ?, ?)',
      [name, email, passwordHash]);
    return lastID;
  }

  // Exclusão por anonimização: remove os dados pessoais e mantém a linha, para que
  // matrículas e pagamentos (histórico financeiro) continuem íntegros.
  async anonymize(id) {
    const { changes } = await this.db.run(
      'UPDATE users SET name = NULL, email = NULL, pass = NULL WHERE id = ? AND email IS NOT NULL', [id]);
    return changes > 0;
  }
}

module.exports = UserModel;
