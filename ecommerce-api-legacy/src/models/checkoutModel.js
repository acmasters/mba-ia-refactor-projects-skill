/**
 * Unidade de trabalho da compra: usuário (se novo), matrícula, pagamento e
 * auditoria são gravados numa única transação.
 */
class CheckoutModel {
    constructor(db, { users, enrollments, payments, auditLogs }) {
        this._db = db;
        this._users = users;
        this._enrollments = enrollments;
        this._payments = payments;
        this._auditLogs = auditLogs;
    }

    registerPurchase({ email, newUser, course, paymentStatus }) {
        return this._db.transaction(async (tx) => {
            // Reconsulta dentro da transação para não duplicar usuário em checkouts concorrentes.
            const existing = await this._users.findByEmail(email, tx);
            if (!existing && !newUser) {
                throw new Error('Dados do novo usuário ausentes');
            }
            const userId = existing ? existing.id : await this._users.create(newUser, tx);
            const enrollmentId = await this._enrollments.create({ userId, courseId: course.id }, tx);
            await this._payments.create({ enrollmentId, amount: course.price, status: paymentStatus }, tx);
            await this._auditLogs.create(`Checkout curso ${course.id} por ${userId}`, tx);
            return { userId, enrollmentId };
        });
    }
}

module.exports = { CheckoutModel };
