const { NotFoundError } = require('../errors');

class UserController {
  constructor({ users }) { this.users = users; }

  // Um único UPDATE: não precisa de transação. Id inexistente ou já excluído => 404.
  async deleteUser(id) {
    if (!await this.users.anonymize(id)) throw new NotFoundError('Usuário não encontrado');
  }
}

module.exports = UserController;
