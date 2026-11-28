const sqlite3 = require('sqlite3');
const { hashPassword } = require('./password');

const SCHEMA = [
    'CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT, email TEXT, pass TEXT)',
    'CREATE TABLE IF NOT EXISTS courses (id INTEGER PRIMARY KEY, title TEXT, price REAL, active INTEGER)',
    'CREATE TABLE IF NOT EXISTS enrollments (id INTEGER PRIMARY KEY, user_id INTEGER, course_id INTEGER)',
    'CREATE TABLE IF NOT EXISTS payments (id INTEGER PRIMARY KEY, enrollment_id INTEGER, amount REAL, status TEXT)',
    'CREATE TABLE IF NOT EXISTS audit_logs (id INTEGER PRIMARY KEY, action TEXT, created_at DATETIME)',
];

/**
 * Encapsula uma conexão SQLite. Toda operação passa por uma fila, de modo que
 * uma transação nunca se mistura com consultas de outras requisições.
 */
class Database {
    constructor(path) {
        this._path = path;
        this._db = null;
        this._queue = Promise.resolve();
    }

    open() {
        return new Promise((resolve, reject) => {
            this._db = new sqlite3.Database(this._path, (err) => (err ? reject(err) : resolve()));
        });
    }

    close() {
        return new Promise((resolve, reject) => {
            this._db.close((err) => (err ? reject(err) : resolve()));
        });
    }

    run(sql, params) {
        return this._exclusive(() => this._run(sql, params));
    }

    get(sql, params) {
        return this._exclusive(() => this._query('get', sql, params));
    }

    all(sql, params) {
        return this._exclusive(() => this._query('all', sql, params));
    }

    transaction(work) {
        return this._exclusive(async () => {
            await this._run('BEGIN IMMEDIATE');
            const tx = {
                run: (sql, params) => this._run(sql, params),
                get: (sql, params) => this._query('get', sql, params),
                all: (sql, params) => this._query('all', sql, params),
            };
            try {
                const result = await work(tx);
                await this._run('COMMIT');
                return result;
            } catch (error) {
                await this._run('ROLLBACK');
                throw error;
            }
        });
    }

    async init() {
        for (const ddl of SCHEMA) {
            await this.run(ddl);
        }
        const existing = await this.get('SELECT COUNT(*) AS total FROM courses');
        if (existing.total === 0) {
            await this._seed();
        }
    }

    async _seed() {
        const passwordHash = await hashPassword('123');
        await this.transaction(async (tx) => {
            await tx.run('INSERT INTO users (name, email, pass) VALUES (?, ?, ?)', ['Leonan', 'leonan@fullcycle.com.br', passwordHash]);
            await tx.run("INSERT INTO courses (title, price, active) VALUES ('Clean Architecture', 997.00, 1), ('Docker', 497.00, 1)");
            await tx.run('INSERT INTO enrollments (user_id, course_id) VALUES (1, 1)');
            await tx.run("INSERT INTO payments (enrollment_id, amount, status) VALUES (1, 997.00, 'PAID')");
        });
    }

    _exclusive(work) {
        const result = this._queue.then(work);
        this._queue = result.catch(() => {});
        return result;
    }

    _run(sql, params = []) {
        return new Promise((resolve, reject) => {
            this._db.run(sql, params, function onDone(err) {
                if (err) return reject(err);
                return resolve({ lastID: this.lastID, changes: this.changes });
            });
        });
    }

    _query(method, sql, params = []) {
        return new Promise((resolve, reject) => {
            this._db[method](sql, params, (err, result) => (err ? reject(err) : resolve(result)));
        });
    }
}

module.exports = { Database };
