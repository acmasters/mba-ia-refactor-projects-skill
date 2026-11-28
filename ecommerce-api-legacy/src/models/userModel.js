class UserModel {
    constructor(db) {
        this._db = db;
    }

    findByEmail(email, executor = this._db) {
        return executor.get('SELECT id, name, email FROM users WHERE email = ?', [email]);
    }

    async create({ name, email, passwordHash }, executor = this._db) {
        const { lastID } = await executor.run(
            'INSERT INTO users (name, email, pass) VALUES (?, ?, ?)',
            [name, email, passwordHash],
        );
        return lastID;
    }

    // Remove o usuário junto com matrículas e pagamentos, para não deixar dados órfãos.
    deleteWithRelations(id) {
        return this._db.transaction(async (tx) => {
            await tx.run(
                'DELETE FROM payments WHERE enrollment_id IN (SELECT id FROM enrollments WHERE user_id = ?)',
                [id],
            );
            await tx.run('DELETE FROM enrollments WHERE user_id = ?', [id]);
            const { changes } = await tx.run('DELETE FROM users WHERE id = ?', [id]);
            return changes > 0;
        });
    }
}

module.exports = { UserModel };
