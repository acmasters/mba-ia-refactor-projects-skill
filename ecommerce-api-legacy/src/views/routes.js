const express = require('express');

// Express 4 não captura rejeições de handlers assíncronos; repassa ao middleware de erro.
const asyncHandler = (handler) => (req, res, next) => {
    Promise.resolve(handler(req, res)).catch(next);
};

function respond(res, { status, body }) {
    return res.status(status).json(body);
}

function createRouter({ checkout, reports, users, adminAuth }) {
    const router = express.Router();

    router.post('/api/checkout', asyncHandler(async (req, res) => {
        respond(res, await checkout.checkout(req.body));
    }));

    router.get('/api/admin/financial-report', adminAuth, asyncHandler(async (req, res) => {
        respond(res, await reports.financialReport());
    }));

    router.delete('/api/users/:id', adminAuth, asyncHandler(async (req, res) => {
        respond(res, await users.remove(req.params.id));
    }));

    return router;
}

module.exports = { createRouter };
