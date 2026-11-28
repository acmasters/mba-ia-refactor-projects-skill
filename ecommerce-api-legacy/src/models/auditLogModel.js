class AuditLogModel {
    constructor(db) {
        this._db = db;
    }

    async create(action, executor = this._db) {
        await executor.run("INSERT INTO audit_logs (action, created_at) VALUES (?, datetime('now'))", [action]);
    }
}

module.exports = { AuditLogModel };
