function parsePort(value) {
    const port = Number.parseInt(value, 10);
    if (!Number.isInteger(port) || port < 0 || port > 65535) {
        throw new Error(`PORT inválida: ${value}`);
    }
    return port;
}

function loadSettings(env = process.env) {
    return Object.freeze({
        port: parsePort(env.PORT ?? '3000'),
        host: env.HOST || '127.0.0.1',
        dbPath: env.DB_PATH || ':memory:',
        adminToken: env.ADMIN_TOKEN || '',
    });
}

module.exports = { loadSettings };
