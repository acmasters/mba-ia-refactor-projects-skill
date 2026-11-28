import os
import tempfile
import unittest
from dataclasses import replace
from datetime import timedelta
from unittest import mock

from sqlalchemy import event

from app import create_app
from config.settings import load_settings
from database import db
from models.category import Category
from models.task import Task
from models.user import User
from repositories.task_repository import TaskRepository
from services.token_service import TokenService
from utils.clock import utc_now


class ApiTestCase(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix='.db')
        os.close(fd)
        self.addCleanup(os.remove, self.path)
        settings = replace(load_settings({'SECRET_KEY': 'test-secret'}), database_uri=f'sqlite:///{self.path}')
        self.app = create_app(settings)
        self.client = self.app.test_client()
        self.admin_id = self.make_user('Admin', 'admin@x.com', 'admin-pass', role='admin')
        self.user_id = self.make_user('Maria', 'maria@x.com', 'maria-pass')
        self.admin = self.login('admin@x.com', 'admin-pass')
        self.user = self.login('maria@x.com', 'maria-pass')

    def make_user(self, name, email, password, role='user', active=True):
        with self.app.app_context():
            user = User(name=name, email=email, role=role, active=active)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            return user.id

    def make_task(self, **fields):
        with self.app.app_context():
            task = Task(**{'title': 'Tarefa de teste', **fields})
            db.session.add(task)
            db.session.commit()
            return task.id

    def make_category(self, name='Backend'):
        with self.app.app_context():
            category = Category(name=name)
            db.session.add(category)
            db.session.commit()
            return category.id

    def login(self, email, password):
        response = self.client.post('/login', json={'email': email, 'password': password})
        return response.get_json().get('token')

    def call(self, method, path, token=None, **kwargs):
        headers = {'Authorization': f'Bearer {token}'} if token else {}
        response = self.client.open(path, method=method, headers=headers, **kwargs)
        return response.status_code, response.get_json()


class AuthenticationTests(ApiTestCase):
    def test_endpoints_protegidos_exigem_token(self):
        for method, path in [('GET', '/tasks'), ('GET', '/users'), ('GET', '/categories'),
                             ('GET', '/reports/summary'), ('DELETE', '/users/1'), ('POST', '/tasks')]:
            status, body = self.call(method, path)
            self.assertEqual((status, body), (401, {'error': 'Autenticação necessária'}), path)

    def test_endpoints_publicos(self):
        self.assertEqual(self.client.get('/').status_code, 200)
        self.assertEqual(self.client.get('/health').get_json()['status'], 'ok')
        self.assertEqual(self.client.post('/login', json={'email': 'x', 'password': 'y'}).status_code, 401)

    def test_token_assinado_valido_invalido_e_expirado(self):
        self.assertEqual(self.call('GET', '/tasks', self.admin)[0], 200)
        self.assertEqual(self.call('GET', '/tasks', self.admin + 'x')[0], 401)
        self.assertEqual(self.call('GET', '/tasks', 'fake-jwt-token-1')[0], 401)
        service = TokenService('test-secret', max_age=-1)
        self.assertIsNone(service.verify(service.issue(1)))

    def test_login_nao_expoe_senha_e_valida_credenciais(self):
        response = self.client.post('/login', json={'email': 'admin@x.com', 'password': 'admin-pass'})
        body = response.get_json()
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('password', body['user'])
        self.assertEqual(self.client.post('/login', json={'email': 'admin@x.com', 'password': 'errada'}).status_code, 401)
        self.assertEqual(self.client.post('/login', json={}).status_code, 400)

    def test_usuario_inativo_nao_loga_e_token_deixa_de_valer(self):
        self.assertEqual(self.call('PUT', f'/users/{self.user_id}', self.admin, json={'active': False})[0], 200)
        self.assertEqual(self.call('GET', '/tasks', self.user)[0], 401)
        self.assertEqual(self.client.post('/login', json={'email': 'maria@x.com', 'password': 'maria-pass'}).status_code, 403)

    def test_hash_md5_legado_e_trocado_no_login(self):
        legacy = '81dc9bdb52d04dc20036dbd8313ed055'  # MD5 de "1234"
        with self.app.app_context():
            db.session.add(User(name='Antigo', email='velho@x.com', password=legacy, role='user'))
            db.session.commit()
        self.assertIsNotNone(self.login('velho@x.com', '1234'))
        with self.app.app_context():
            stored = db.session.scalar(db.select(User.password).where(User.email == 'velho@x.com'))
        self.assertNotEqual(stored, legacy)
        self.assertIsNotNone(self.login('velho@x.com', '1234'))


class UserTests(ApiTestCase):
    def test_respostas_nunca_incluem_o_hash_da_senha(self):
        _, listed = self.call('GET', '/users', self.admin)
        _, detail = self.call('GET', f'/users/{self.user_id}', self.admin)
        _, created = self.call('POST', '/users', json={'name': 'Ana', 'email': 'ana@x.com', 'password': 'abcd'})
        _, updated = self.call('PUT', f'/users/{self.user_id}', self.user, json={'name': 'Maria S'})
        for body in (*listed, detail, created, updated):
            self.assertNotIn('password', body)

    def test_cadastro_anonimo_nao_cria_admin(self):
        payload = {'name': 'Eve', 'email': 'eve@x.com', 'password': 'abcd', 'role': 'admin'}
        self.assertEqual(self.call('POST', '/users', json=payload)[0], 403)
        self.assertEqual(self.call('POST', '/users', self.user, json=payload)[0], 403)
        status, body = self.call('POST', '/users', self.admin, json=payload)
        self.assertEqual((status, body['role']), (201, 'admin'))
        status, body = self.call('POST', '/users', json={**payload, 'email': 'e2@x.com', 'role': 'user'})
        self.assertEqual((status, body['role']), (201, 'user'))

    def test_validacoes_de_cadastro(self):
        base = {'name': 'Ana', 'email': 'ana@x.com', 'password': 'abcd'}
        self.assertEqual(self.call('POST', '/users', json={**base, 'email': 'invalido'})[1], {'error': 'Email inválido'})
        self.assertEqual(self.call('POST', '/users', json={**base, 'password': '1'})[0], 400)
        self.assertEqual(self.call('POST', '/users', json={**base, 'email': 'maria@x.com'})[0], 409)
        self.assertEqual(self.call('POST', '/users', json={**base, 'role': 'deus'})[0], 400)

    def test_somente_o_proprio_usuario_ou_admin_altera_e_exclui(self):
        other = self.make_user('Pedro', 'pedro@x.com', 'pedro-pass')
        self.assertEqual(self.call('PUT', f'/users/{other}', self.user, json={'name': 'X'})[0], 403)
        self.assertEqual(self.call('DELETE', f'/users/{other}', self.user)[0], 403)
        self.assertEqual(self.call('PUT', f'/users/{self.user_id}', self.user, json={'role': 'admin'})[0], 403)
        self.assertEqual(self.call('PUT', f'/users/{self.user_id}', self.user, json={'active': False})[0], 403)
        self.assertEqual(self.call('PUT', f'/users/{other}', self.admin, json={'role': 'manager'})[0], 200)

    def test_exclusao_remove_as_tasks_do_usuario(self):
        task_id = self.make_task(user_id=self.user_id)
        self.assertEqual(self.call('DELETE', f'/users/{self.user_id}', self.user)[0], 200)
        self.assertEqual(self.call('GET', f'/tasks/{task_id}', self.admin)[0], 404)

    def test_tasks_do_usuario_com_overdue(self):
        self.make_task(user_id=self.user_id, due_date=utc_now() - timedelta(days=2))
        status, body = self.call('GET', f'/users/{self.user_id}/tasks', self.admin)
        self.assertEqual((status, body[0]['overdue']), (200, True))


class TaskTests(ApiTestCase):
    def test_crud_completo(self):
        status, created = self.call('POST', '/tasks', self.admin, json={
            'title': 'Nova task', 'priority': 2, 'user_id': self.user_id, 'due_date': '2030-01-01', 'tags': ['a', 'b']})
        self.assertEqual((status, created['tags'], created['priority']), (201, ['a', 'b'], 2))
        task_id = created['id']
        status, updated = self.call('PUT', f'/tasks/{task_id}', self.admin, json={'status': 'done', 'priority': 1})
        self.assertEqual((status, updated['status'], updated['priority']), (200, 'done', 1))
        status, detail = self.call('GET', f'/tasks/{task_id}', self.admin)
        self.assertEqual((status, detail['overdue']), (200, False))
        self.assertEqual(self.call('DELETE', f'/tasks/{task_id}', self.admin)[0], 200)
        self.assertEqual(self.call('GET', f'/tasks/{task_id}', self.admin)[0], 404)

    def test_entradas_invalidas_retornam_400_e_nao_500(self):
        casos = [
            {'title': 'ab'},
            {'title': 'Nova task', 'status': 'x'},
            {'title': 'Nova task', 'priority': 9},
            {'title': 'Nova task', 'priority': 'alta'},
            {'title': 'Nova task', 'due_date': '31/12/2030'},
            {'title': 'Nova task', 'tags': 5},
        ]
        for payload in casos:
            self.assertEqual(self.call('POST', '/tasks', self.admin, json=payload)[0], 400, payload)
        self.assertEqual(self.call('POST', '/tasks', self.admin, json={'title': 'Nova task', 'user_id': 999})[0], 404)
        self.assertEqual(self.call('POST', '/tasks', self.admin, data='x')[1], {'error': 'Dados inválidos'})
        self.assertEqual(self.call('GET', '/tasks/search?priority=abc', self.admin)[0], 400)

    def test_busca_estatisticas_e_atraso(self):
        self.make_task(title='Corrigir bug', status='pending', priority=1, due_date=utc_now() - timedelta(days=1))
        self.make_task(title='Feature pronta', status='done', priority=3, due_date=utc_now() - timedelta(days=1))
        self.make_task(title='Outra', status='pending', priority=3)
        _, found = self.call('GET', '/tasks/search?q=bug', self.admin)
        self.assertEqual([t['title'] for t in found], ['Corrigir bug'])
        _, found = self.call('GET', '/tasks/search?status=pending&priority=3', self.admin)
        self.assertEqual([t['title'] for t in found], ['Outra'])
        _, stats = self.call('GET', '/tasks/stats', self.admin)
        self.assertEqual((stats['total'], stats['done'], stats['pending'], stats['overdue']), (3, 1, 2, 1))
        self.assertEqual(stats['completion_rate'], 33.33)

    def test_listagem_usa_numero_fixo_de_queries(self):
        category_id = self.make_category()
        for index in range(12):
            self.make_task(title=f'Tarefa {index:02d}', user_id=self.user_id, category_id=category_id)
        statements = []

        def count(conn, cursor, statement, *args):
            statements.append(statement)

        with self.app.app_context():
            engine = db.engine
        event.listen(engine, 'before_cursor_execute', count)
        try:
            status, body = self.call('GET', '/tasks', self.admin)
        finally:
            event.remove(engine, 'before_cursor_execute', count)
        self.assertEqual((status, len(body)), (200, 12))
        self.assertEqual(body[0]['user_name'], 'Maria')
        self.assertEqual(body[0]['category_name'], 'Backend')
        self.assertLessEqual(len(statements), 3)

    def test_paginacao_opcional(self):
        for index in range(5):
            self.make_task(title=f'Tarefa {index}')
        self.assertEqual(len(self.call('GET', '/tasks', self.admin)[1]), 5)
        _, page = self.call('GET', '/tasks?page=2&per_page=2', self.admin)
        self.assertEqual([t['title'] for t in page], ['Tarefa 2', 'Tarefa 3'])
        self.assertEqual(self.call('GET', '/tasks?page=0', self.admin)[0], 400)
        self.assertEqual(self.call('GET', '/users?per_page=x', self.admin)[0], 400)

    def test_erro_inesperado_vira_500_generico(self):
        with mock.patch.object(TaskRepository, 'count', side_effect=RuntimeError('detalhe interno')):
            status, body = self.call('GET', '/tasks/stats', self.admin)
        self.assertEqual((status, body), (500, {'error': 'Erro interno do servidor'}))

    def test_rota_inexistente_retorna_json(self):
        status, body = self.call('GET', '/nada', self.admin)
        self.assertEqual((status, body), (404, {'error': 'Not Found'}))


class CategoryAndReportTests(ApiTestCase):
    def test_categorias_validam_cor_e_contam_tasks(self):
        self.assertEqual(self.call('POST', '/categories', self.admin, json={'name': 'X', 'color': 'vermelho'})[0], 400)
        status, created = self.call('POST', '/categories', self.admin, json={'name': 'Backend', 'color': '#112233'})
        self.assertEqual(status, 201)
        self.make_task(category_id=created['id'])
        _, listed = self.call('GET', '/categories', self.admin)
        self.assertEqual(listed[0]['task_count'], 1)
        self.assertEqual(self.call('PUT', f"/categories/{created['id']}", self.admin, data='x')[0], 400)

    def test_excluir_categoria_zera_a_referencia_das_tasks(self):
        category_id = self.make_category()
        task_id = self.make_task(category_id=category_id)
        self.assertEqual(self.call('DELETE', f'/categories/{category_id}', self.admin)[0], 200)
        self.assertIsNone(self.call('GET', f'/tasks/{task_id}', self.admin)[1]['category_id'])

    def test_relatorios(self):
        self.make_task(user_id=self.user_id, status='done', priority=1)
        self.make_task(user_id=self.user_id, status='pending', priority=2, due_date=utc_now() - timedelta(days=3))
        _, summary = self.call('GET', '/reports/summary', self.admin)
        self.assertEqual(summary['overview'], {'total_tasks': 2, 'total_users': 2, 'total_categories': 0})
        self.assertEqual(summary['tasks_by_status'], {'pending': 1, 'in_progress': 0, 'done': 1, 'cancelled': 0})
        self.assertEqual(summary['tasks_by_priority']['critical'], 1)
        self.assertEqual(summary['overdue']['count'], 1)
        self.assertEqual(summary['overdue']['tasks'][0]['days_overdue'], 3)
        maria = next(u for u in summary['user_productivity'] if u['user_id'] == self.user_id)
        self.assertEqual((maria['total_tasks'], maria['completed_tasks'], maria['completion_rate']), (2, 1, 50.0))
        _, report = self.call('GET', f'/reports/user/{self.user_id}', self.admin)
        self.assertEqual((report['statistics']['total_tasks'], report['statistics']['high_priority']), (2, 2))
        self.assertEqual(self.call('GET', '/reports/user/999', self.admin)[0], 404)


class SeedTests(unittest.TestCase):
    def test_seed_recusa_banco_com_dados_a_menos_que_use_reset(self):
        import seed

        fd, path = tempfile.mkstemp(suffix='.db')
        os.close(fd)
        self.addCleanup(os.remove, path)
        with mock.patch.dict(os.environ, {'DATABASE_URI': f'sqlite:///{path}'}):
            with mock.patch('builtins.print'):
                self.assertTrue(seed.seed_data())
                self.assertFalse(seed.seed_data())
                self.assertTrue(seed.seed_data(reset=True))


if __name__ == '__main__':
    unittest.main()
