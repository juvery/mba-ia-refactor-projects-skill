const { AsyncLocalStorage } = require('node:async_hooks');
const sqlite3 = require('sqlite3').verbose();
const { hashPassword } = require('./password');
const { PAYMENT_STATUS } = require('./paymentStatus');

const SCHEMA = [
  'CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT, email TEXT, pass TEXT)',
  'CREATE TABLE IF NOT EXISTS courses (id INTEGER PRIMARY KEY, title TEXT, price REAL, active INTEGER)',
  'CREATE TABLE IF NOT EXISTS enrollments (id INTEGER PRIMARY KEY, user_id INTEGER, course_id INTEGER)',
  'CREATE TABLE IF NOT EXISTS payments (id INTEGER PRIMARY KEY, enrollment_id INTEGER, amount REAL, status TEXT)',
  'CREATE TABLE IF NOT EXISTS audit_logs (id INTEGER PRIMARY KEY, action TEXT, created_at DATETIME)',
];

function open(path) {
  return new Promise((resolve, reject) => {
    const connection = new sqlite3.Database(path, (err) => (err ? reject(err) : resolve(connection)));
  });
}

// A conexão é única (':memory:' é um banco por conexão), e o SQLite trata como parte
// da transação aberta qualquer comando que chegue por ela. Por isso todo acesso passa
// por uma fila: uma leitura ou gravação avulsa espera a transação em curso terminar, em
// vez de ler dados ainda não confirmados ou ser desfeita pelo ROLLBACK de outra requisição.
// O código que já está dentro de uma transação usa a conexão direto (sem reentrar na fila,
// o que travaria): o AsyncLocalStorage marca esse contexto.
class Database {
  constructor(connection) {
    this.connection = connection;
    this.queue = Promise.resolve();
    this.context = new AsyncLocalStorage();
  }

  run(sql, params = []) {
    return this.#execute(() => this.#run(sql, params));
  }

  get(sql, params = []) {
    return this.#execute(() => new Promise((resolve, reject) => {
      this.connection.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)));
    }));
  }

  all(sql, params = []) {
    return this.#execute(() => new Promise((resolve, reject) => {
      this.connection.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)));
    }));
  }

  transaction(work) {
    if (this.#insideTransaction()) return work(); // junta-se à transação em curso
    return this.#enqueue(() => this.context.run(true, async () => {
      await this.#run('BEGIN');
      try {
        const result = await work();
        await this.#run('COMMIT');
        return result;
      } catch (err) {
        await this.#run('ROLLBACK');
        throw err;
      }
    }));
  }

  #insideTransaction() {
    return this.context.getStore() === true;
  }

  #execute(operation) {
    return this.#insideTransaction() ? operation() : this.#enqueue(operation);
  }

  #enqueue(operation) {
    const execution = this.queue.then(operation);
    this.queue = execution.catch(() => {});
    return execution;
  }

  #run(sql, params = []) {
    return new Promise((resolve, reject) => {
      this.connection.run(sql, params, function onRun(err) {
        if (err) reject(err);
        else resolve({ lastID: this.lastID, changes: this.changes });
      });
    });
  }
}

async function seed(db) {
  const { total } = await db.get('SELECT COUNT(*) AS total FROM courses');
  if (total > 0) return;

  const user = await db.run('INSERT INTO users (name, email, pass) VALUES (?, ?, ?)',
    ['Leonan', 'leonan@fullcycle.com.br', await hashPassword('123')]);
  const course = await db.run('INSERT INTO courses (title, price, active) VALUES (?, ?, 1)', ['Clean Architecture', 997]);
  await db.run('INSERT INTO courses (title, price, active) VALUES (?, ?, 1)', ['Docker', 497]);
  const enrollment = await db.run('INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)', [user.lastID, course.lastID]);
  await db.run('INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)',
    [enrollment.lastID, 997, PAYMENT_STATUS.PAID]);
}

async function createDatabase(path) {
  const db = new Database(await open(path));
  await db.transaction(async () => {
    for (const statement of SCHEMA) await db.run(statement);
    await seed(db);
  });
  return db;
}

module.exports = { createDatabase };
