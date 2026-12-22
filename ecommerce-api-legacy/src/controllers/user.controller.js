const { NotFoundError } = require('../errors');

class UserController {
  constructor({ db, users, enrollments, payments }) {
    Object.assign(this, { db, users, enrollments, payments });
  }

  deleteUser(id) {
    return this.db.transaction(async () => {
      await this.payments.deleteByUser(id);
      await this.enrollments.deleteByUser(id);
      if (!await this.users.delete(id)) throw new NotFoundError('Usuário não encontrado');
    });
  }
}

module.exports = UserController;
