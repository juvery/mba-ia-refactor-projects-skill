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

  async delete(id) {
    const { changes } = await this.db.run('DELETE FROM users WHERE id = ?', [id]);
    return changes > 0;
  }
}

module.exports = UserModel;
