const assert = require('node:assert/strict');
const { after, before, describe, it } = require('node:test');

const { createApp } = require('../src/app');

const ADMIN = { 'X-Admin-Token': 'token-de-teste' };
const JSON_HEADERS = { 'Content-Type': 'application/json' };

describe('API do LMS', () => {
    let server;
    let db;
    let baseUrl;
    const logged = [];

    const logger = {
        info: (message, meta) => logged.push(JSON.stringify({ message, meta })),
        warn: (message, meta) => logged.push(JSON.stringify({ message, meta })),
        error: (message, meta) => logged.push(JSON.stringify({ message, meta })),
    };

    async function call(method, path, { body, headers = {} } = {}) {
        const response = await fetch(`${baseUrl}${path}`, {
            method,
            headers: body === undefined ? headers : { ...JSON_HEADERS, ...headers },
            body: body === undefined ? undefined : JSON.stringify(body),
        });
        return { status: response.status, body: await response.json() };
    }

    const checkoutBody = (overrides = {}) => ({
        usr: 'Guilherme',
        eml: 'gui@fullcycle.com.br',
        pwd: 'senhaforte',
        c_id: 2,
        card: '4111222233334444',
        ...overrides,
    });

    before(async () => {
        const created = await createApp({ port: 0, host: '127.0.0.1', dbPath: ':memory:', adminToken: 'token-de-teste' }, logger);
        db = created.db;
        await new Promise((resolve) => {
            server = created.app.listen(0, '127.0.0.1', resolve);
        });
        baseUrl = `http://127.0.0.1:${server.address().port}`;
    });

    after(async () => {
        await new Promise((resolve) => server.close(resolve));
        await db.close();
    });

    it('checkout de usuário novo aprova, matricula e responde como o original', async () => {
        const result = await call('POST', '/api/checkout', { body: checkoutBody() });
        assert.deepEqual(result, { status: 200, body: { msg: 'Sucesso', enrollment_id: 2 } });
    });

    it('não registra número do cartão nem segredos nos logs', () => {
        const output = logged.join('\n');
        assert.ok(output.includes('****4444'));
        assert.ok(!output.includes('4111222233334444'));
        assert.ok(!output.includes('pk_live'));
    });

    it('guarda a senha com scrypt e salt, sem colidir por prefixo', async () => {
        await call('POST', '/api/checkout', { body: checkoutBody({ eml: 'a@x.com', pwd: 'senhaAAAA' }) });
        await call('POST', '/api/checkout', { body: checkoutBody({ eml: 'b@x.com', pwd: 'senhaBBBB' }) });
        const rows = await db.all("SELECT pass FROM users WHERE email IN ('a@x.com', 'b@x.com')");
        assert.equal(rows.length, 2);
        assert.ok(rows.every((row) => row.pass.startsWith('scrypt$')));
        assert.notEqual(rows[0].pass, rows[1].pass);
    });

    it('cartão recusado responde 400 e não cria usuário', async () => {
        const result = await call('POST', '/api/checkout', {
            body: checkoutBody({ usr: 'Joao', eml: 'joao@teste.com', pwd: '123', c_id: 1, card: '5111222233334444' }),
        });
        assert.deepEqual(result, { status: 400, body: { erro: 'Pagamento recusado' } });
        assert.equal(await db.get("SELECT id FROM users WHERE email = 'joao@teste.com'"), undefined);
    });

    it('usuário existente compra sem informar senha', async () => {
        const result = await call('POST', '/api/checkout', {
            body: { usr: 'Leonan', eml: 'leonan@fullcycle.com.br', c_id: 1, card: '4000000000000001' },
        });
        assert.equal(result.status, 200);
        assert.equal((await db.all("SELECT id FROM users WHERE email = 'leonan@fullcycle.com.br'")).length, 1);
    });

    it('valida entrada e curso', async () => {
        assert.equal((await call('POST', '/api/checkout', { body: { usr: 'X' } })).status, 400);
        assert.equal((await call('POST', '/api/checkout', { body: checkoutBody({ c_id: 999 }) })).status, 404);
        assert.equal((await call('POST', '/api/checkout', { body: checkoutBody({ eml: 'invalido' }) })).status, 400);
        assert.equal((await call('POST', '/api/checkout', { body: checkoutBody({ card: 'abc' }) })).status, 400);
        const semSenha = await call('POST', '/api/checkout', { body: checkoutBody({ eml: 'novo@x.com', pwd: undefined }) });
        assert.equal(semSenha.status, 400);
    });

    it('JSON malformado responde 400 em JSON', async () => {
        const response = await fetch(`${baseUrl}/api/checkout`, { method: 'POST', headers: JSON_HEADERS, body: '{x' });
        assert.equal(response.status, 400);
        assert.deepEqual(await response.json(), { erro: 'JSON inválido' });
    });

    it('endpoints administrativos exigem o token', async () => {
        assert.equal((await call('GET', '/api/admin/financial-report')).status, 403);
        assert.equal((await call('GET', '/api/admin/financial-report', { headers: { 'X-Admin-Token': 'errado' } })).status, 403);
        assert.equal((await call('DELETE', '/api/users/1')).status, 403);
    });

    it('relatório financeiro soma só pagamentos PAID, em ordem estável', async () => {
        const result = await call('GET', '/api/admin/financial-report', { headers: ADMIN });
        assert.equal(result.status, 200);
        assert.deepEqual(result.body.map((entry) => entry.course), ['Clean Architecture', 'Docker']);
        const [clean, docker] = result.body;
        assert.equal(clean.revenue, 997 + 997);
        assert.deepEqual(clean.students.map((s) => s.student), ['Leonan', 'Leonan']);
        assert.ok(docker.students.some((s) => s.student === 'Guilherme' && s.paid === 497));
    });

    it('excluir usuário remove matrículas e pagamentos e responde 404 se não existir', async () => {
        const antes = await db.get('SELECT COUNT(*) AS total FROM enrollments WHERE user_id = 1');
        assert.ok(antes.total > 0);

        const removido = await call('DELETE', '/api/users/1', { headers: ADMIN });
        assert.deepEqual(removido, { status: 200, body: { msg: 'Usuário deletado' } });
        assert.equal((await db.get('SELECT COUNT(*) AS total FROM enrollments WHERE user_id = 1')).total, 0);
        const orfaos = await db.get('SELECT COUNT(*) AS total FROM payments WHERE enrollment_id NOT IN (SELECT id FROM enrollments)');
        assert.equal(orfaos.total, 0);

        assert.equal((await call('DELETE', '/api/users/1', { headers: ADMIN })).status, 404);
        assert.equal((await call('DELETE', '/api/users/abc', { headers: ADMIN })).status, 400);

        const relatorio = await call('GET', '/api/admin/financial-report', { headers: ADMIN });
        assert.ok(relatorio.body.every((c) => c.students.every((s) => s.student !== 'Unknown')));
    });
});
