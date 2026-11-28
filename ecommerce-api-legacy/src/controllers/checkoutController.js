const { hashPassword } = require('../models/password');
const { PAYMENT_STATUS } = require('../models/paymentModel');

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const CARD_PATTERN = /^\d{12,19}$/;

function parseCheckoutInput(body) {
    const { usr, eml, pwd, c_id: courseIdRaw, card } = body && typeof body === 'object' ? body : {};
    if (!usr || !eml || !courseIdRaw || !card) {
        return { error: 'Campos obrigatórios: usr, eml, c_id, card' };
    }
    if (typeof usr !== 'string') return { error: 'usr deve ser texto' };
    if (typeof eml !== 'string' || !EMAIL_PATTERN.test(eml)) return { error: 'eml inválido' };
    if (typeof card !== 'string' || !CARD_PATTERN.test(card)) return { error: 'card inválido' };
    if (pwd !== undefined && typeof pwd !== 'string') return { error: 'pwd deve ser texto' };

    const courseId = Number(courseIdRaw);
    if (!Number.isInteger(courseId) || courseId <= 0) return { error: 'c_id inválido' };

    return { value: { name: usr, email: eml, password: pwd, courseId, cardNumber: card } };
}

class CheckoutController {
    constructor({ users, courses, checkout, paymentGateway, logger }) {
        this._users = users;
        this._courses = courses;
        this._checkout = checkout;
        this._paymentGateway = paymentGateway;
        this._logger = logger;
    }

    async checkout(body) {
        const { value: input, error } = parseCheckoutInput(body);
        if (error) return { status: 400, body: { erro: error } };

        const course = await this._courses.findActiveById(input.courseId);
        if (!course) return { status: 404, body: { erro: 'Curso não encontrado' } };

        const existingUser = await this._users.findByEmail(input.email);
        let newUser = null;
        if (!existingUser) {
            if (!input.password) {
                return { status: 400, body: { erro: 'pwd é obrigatório para novo usuário' } };
            }
            newUser = {
                name: input.name,
                email: input.email,
                passwordHash: await hashPassword(input.password),
            };
        }

        // O pagamento é decidido antes de qualquer gravação: cartão recusado não cria usuário.
        const payment = await this._paymentGateway.charge({ cardNumber: input.cardNumber, amount: course.price });
        if (payment.status === PAYMENT_STATUS.DENIED) {
            return { status: 400, body: { erro: 'Pagamento recusado' } };
        }

        const { userId, enrollmentId } = await this._checkout.registerPurchase({
            email: input.email,
            newUser,
            course,
            paymentStatus: payment.status,
        });
        this._logger.info('Checkout concluído', { curso: course.id, usuario: userId, matricula: enrollmentId });
        return { status: 200, body: { msg: 'Sucesso', enrollment_id: enrollmentId } };
    }
}

module.exports = { CheckoutController };
