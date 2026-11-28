const express = require('express');

const { loadSettings } = require('./config/settings');
const { CheckoutController } = require('./controllers/checkoutController');
const { ReportController } = require('./controllers/reportController');
const { UserController } = require('./controllers/userController');
const { createAdminAuth } = require('./middlewares/adminAuth');
const { createErrorHandler } = require('./middlewares/errorHandler');
const { AuditLogModel } = require('./models/auditLogModel');
const { CheckoutModel } = require('./models/checkoutModel');
const { CourseModel } = require('./models/courseModel');
const { Database } = require('./models/database');
const { EnrollmentModel } = require('./models/enrollmentModel');
const { PaymentModel } = require('./models/paymentModel');
const { ReportModel } = require('./models/reportModel');
const { UserModel } = require('./models/userModel');
const { PaymentGateway } = require('./services/paymentGateway');
const { createLogger } = require('./utils/logger');
const { createRouter } = require('./views/routes');

async function createApp(settings, logger = createLogger()) {
    const db = new Database(settings.dbPath);
    await db.open();
    await db.init();

    const users = new UserModel(db);
    const courses = new CourseModel(db);
    const enrollments = new EnrollmentModel(db);
    const payments = new PaymentModel(db);
    const auditLogs = new AuditLogModel(db);
    const checkoutModel = new CheckoutModel(db, { users, enrollments, payments, auditLogs });

    const app = express();
    app.use(express.json());
    app.use(createRouter({
        checkout: new CheckoutController({
            users,
            courses,
            checkout: checkoutModel,
            paymentGateway: new PaymentGateway(logger),
            logger,
        }),
        reports: new ReportController({ reports: new ReportModel(db) }),
        users: new UserController({ users, logger }),
        adminAuth: createAdminAuth(settings.adminToken),
    }));
    app.use(createErrorHandler(logger));

    return { app, db };
}

async function main() {
    const settings = loadSettings();
    const logger = createLogger();
    const { app } = await createApp(settings, logger);
    app.listen(settings.port, settings.host, () => {
        logger.info(`Frankenstein LMS rodando na porta ${settings.port}...`);
    });
}

if (require.main === module) {
    main().catch((error) => {
        console.error('Falha ao iniciar a aplicação:', error.message);
        process.exit(1);
    });
}

module.exports = { createApp };
