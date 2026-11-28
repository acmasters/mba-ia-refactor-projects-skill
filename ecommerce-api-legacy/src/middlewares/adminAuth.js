const crypto = require('node:crypto');

const ADMIN_TOKEN_HEADER = 'X-Admin-Token';

function tokensMatch(received, expected) {
    const a = Buffer.from(received);
    const b = Buffer.from(expected);
    return a.length === b.length && crypto.timingSafeEqual(a, b);
}

function createAdminAuth(adminToken) {
    return (req, res, next) => {
        if (!adminToken) {
            return res.status(403).json({ erro: 'Operação administrativa desabilitada' });
        }
        if (!tokensMatch(req.get(ADMIN_TOKEN_HEADER) || '', adminToken)) {
            return res.status(403).json({ erro: 'Não autorizado' });
        }
        return next();
    };
}

module.exports = { createAdminAuth };
