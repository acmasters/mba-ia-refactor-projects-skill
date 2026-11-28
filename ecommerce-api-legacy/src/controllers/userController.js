class UserController {
    constructor({ users, logger }) {
        this._users = users;
        this._logger = logger;
    }

    async remove(idParam) {
        if (!/^\d+$/.test(String(idParam))) {
            return { status: 400, body: { erro: 'ID inválido' } };
        }
        const id = Number(idParam);
        const removed = await this._users.deleteWithRelations(id);
        if (!removed) return { status: 404, body: { erro: 'Usuário não encontrado' } };

        this._logger.info('Usuário removido com matrículas e pagamentos', { usuario: id });
        return { status: 200, body: { msg: 'Usuário deletado' } };
    }
}

module.exports = { UserController };
