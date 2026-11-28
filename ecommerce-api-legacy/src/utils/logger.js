function createLogger({ silent = false } = {}) {
    const write = (level, message, meta) => {
        if (silent) return;
        const suffix = meta ? ` ${JSON.stringify(meta)}` : '';
        const line = `[${new Date().toISOString()}] ${level.toUpperCase()} ${message}${suffix}`;
        (level === 'error' ? console.error : console.log)(line);
    };

    return {
        info: (message, meta) => write('info', message, meta),
        warn: (message, meta) => write('warn', message, meta),
        error: (message, meta) => write('error', message, meta),
    };
}

module.exports = { createLogger };
