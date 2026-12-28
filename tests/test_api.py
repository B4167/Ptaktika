"""Integration checks on an isolated copy of the local database.
Run: python -m unittest discover -s tests -v
"""
import datetime
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import unittest
import urllib.error
import urllib.request
import uuid
from http.cookiejar import CookieJar

import argon2
import pymysql

from infrastructure.db.mysql_local import DB_CONFIG

ROOT = Path(__file__).resolve().parents[1]


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = 'ptaktika_test_' + uuid.uuid4().hex[:10]
        cls.conn = pymysql.connect(**dict(DB_CONFIG, charset='utf8mb4'))
        cls.process = None
        try:
            with cls.conn.cursor() as q:
                q.execute('CREATE DATABASE `' + cls.db + '` CHARACTER SET utf8mb4')
                q.execute('SHOW TABLES')
                tables = [r[0] for r in q.fetchall()]
                q.execute('SET FOREIGN_KEY_CHECKS=0')
                for table in tables:
                    q.execute('SHOW CREATE TABLE `' + table + '`')
                    ddl = q.fetchone()[1]
                    q.execute(ddl.replace('CREATE TABLE `' + table + '`',
                                          'CREATE TABLE `' + cls.db + '`.`' + table + '`', 1))
                    q.execute('INSERT INTO `' + cls.db + '`.`' + table + '` SELECT * FROM `' + table + '`')
                q.execute('SET FOREIGN_KEY_CHECKS=1')
                q.execute('USE `' + cls.db + '`')
                # Ensure the current vacancy migration exists in this isolated DB.
                q.execute("""CREATE TABLE IF NOT EXISTS vacancies (
                    vacancy_id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                    created_by_user_id BIGINT UNSIGNED NOT NULL,
                    vacancy_title VARCHAR(255) NOT NULL,
                    vacancy_description TEXT NOT NULL,
                    vacancy_topic VARCHAR(100) NOT NULL,
                    vacancy_salary_min DECIMAL(10,2) NULL,
                    vacancy_salary_max DECIMAL(10,2) NULL,
                    vacancy_location VARCHAR(255) NULL,
                    vacancy_is_archived TINYINT(1) NOT NULL DEFAULT 0,
                    vacancy_created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    vacancy_updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    KEY vacancies_topic_idx (vacancy_topic),
                    KEY vacancies_archived_created_idx (vacancy_is_archived,vacancy_created_at),
                    KEY vacancies_created_by_idx (created_by_user_id),
                    CONSTRAINT vacancies_created_by_user_fk FOREIGN KEY(created_by_user_id) REFERENCES users(user_id) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""")
                q.execute("""CREATE TABLE IF NOT EXISTS vacancy_applications (
                    application_id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                    vacancy_id INT NOT NULL,
                    user_id BIGINT UNSIGNED NOT NULL,
                    applied_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE KEY vacancy_applications_vacancy_user_unique (vacancy_id,user_id),
                    KEY vacancy_applications_user_idx (user_id),
                    CONSTRAINT vacancy_applications_vacancy_fk FOREIGN KEY(vacancy_id) REFERENCES vacancies(vacancy_id) ON DELETE CASCADE,
                    CONSTRAINT vacancy_applications_user_fk FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""")
                q.execute("""CREATE TABLE IF NOT EXISTS resumes (
                    resume_id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                    user_id BIGINT UNSIGNED NOT NULL,
                    full_name VARCHAR(255) NOT NULL,
                    phone VARCHAR(50) NOT NULL,
                    email VARCHAR(255) NOT NULL,
                    work_experience JSON NOT NULL,
                    skills JSON NOT NULL,
                    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    UNIQUE KEY resumes_user_unique (user_id),
                    CONSTRAINT resumes_user_fk FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""")
                q.execute("""CREATE TABLE IF NOT EXISTS user_files (
                    file_id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                    file_name VARCHAR(255) NOT NULL,
                    file_path VARCHAR(500) NOT NULL,
                    user_id BIGINT UNSIGNED NOT NULL,
                    uploaded_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    KEY user_files_user_idx(user_id),
                    CONSTRAINT user_files_user_fk FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""")
                q.execute("""CREATE TABLE IF NOT EXISTS file_links (
                    link_id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                    file_id INT NOT NULL,
                    link_uuid CHAR(36) NOT NULL UNIQUE,
                    one_time TINYINT(1) NOT NULL DEFAULT 0,
                    expires_at TIMESTAMP NULL DEFAULT NULL,
                    download_count INT NOT NULL DEFAULT 0,
                    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    used_at TIMESTAMP NULL DEFAULT NULL,
                    KEY file_links_file_idx (file_id),
                    KEY file_links_expires_at_idx (expires_at),
                    CONSTRAINT file_links_file_fk FOREIGN KEY(file_id) REFERENCES user_files(file_id) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""")
                q.execute("""CREATE TABLE IF NOT EXISTS cars (
                    car_id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                    car_brand VARCHAR(100) NOT NULL,
                    car_model VARCHAR(100) NOT NULL,
                    car_year INT NOT NULL,
                    car_color VARCHAR(50) DEFAULT NULL,
                    car_price DECIMAL(12,2) NOT NULL DEFAULT 0.00,
                    car_mileage INT NOT NULL DEFAULT 0,
                    car_description VARCHAR(500) DEFAULT NULL,
                    car_is_available TINYINT(1) NOT NULL DEFAULT 1,
                    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""")
                from domain.roles.permissions import Permissions
                q.execute("SELECT COUNT(*) FROM information_schema.columns WHERE table_schema=%s AND table_name='vacancy_applications' AND column_name='resume_id'", (cls.db,))
                if q.fetchone()[0] == 0:
                    q.execute('ALTER TABLE vacancy_applications ADD COLUMN resume_id INT NULL AFTER user_id')
                    q.execute('ALTER TABLE vacancy_applications ADD KEY vacancy_applications_vacancy_idx (vacancy_id)')
                    q.execute('ALTER TABLE vacancy_applications DROP INDEX vacancy_applications_vacancy_user_unique')
                    q.execute('ALTER TABLE vacancy_applications ADD UNIQUE KEY vacancy_applications_vacancy_user_resume_unique (vacancy_id,user_id,resume_id)')
                    q.execute('ALTER TABLE vacancy_applications ADD KEY vacancy_applications_resume_idx (resume_id)')
                    q.execute('ALTER TABLE vacancy_applications ADD CONSTRAINT vacancy_applications_resume_fk FOREIGN KEY(resume_id) REFERENCES resumes(resume_id) ON DELETE CASCADE')
                    q.execute('ALTER TABLE vacancy_applications MODIFY resume_id INT NOT NULL')
                from domain.roles.permissions import Permissions
                for permission in Permissions:
                    q.execute("INSERT INTO permission(permission_name) VALUES(%s) ON DUPLICATE KEY UPDATE permission_name=VALUES(permission_name)",
                              (permission.value,))
                role_links = {
                    1: [p.value for p in Permissions],
                    2: [p.value for p in Permissions if p.name in ('UserRead','MenuRead','RoleRead','ProductRead','CartRead','CartWrite','CartUpdate','CartDelete','VacancyRead','VacancyApply','ResumeRead','ResumeWrite','ResumeUpdate','ResumeDelete','FileRead','FileWrite','CarRead')],
                    3: [p.value for p in Permissions if p.name in ('UserRead','MenuRead','RoleRead','ProductRead','ProductWrite','ProductUpdate','ProductDelete','CartRead','CartWrite','CartUpdate','CartDelete','VacancyRead','VacancyWrite','VacancyUpdate','VacancyDelete','VacancyArchive','VacancyApply','ResumeRead','ResumeWrite','ResumeUpdate','ResumeDelete','FileRead','FileWrite','CarRead','CarWrite','CarUpdate','CarDelete')],
                }
                for role_id, names in role_links.items():
                    for permission_name in names:
                        q.execute("""INSERT INTO role_permission(role_id,permission_id)
                                     SELECT %s,permission_id FROM permission WHERE permission_name=%s
                                     ON DUPLICATE KEY UPDATE role_id=VALUES(role_id)""",
                                  (role_id, permission_name))
                q.execute("INSERT INTO resumes(user_id,full_name,phone,email,work_experience,skills) VALUES(2,'Maria Smirnova','+79990000002','maria.smirnova@example.com','[]','[\"python\"]')")
                q.execute('SELECT resume_id FROM resumes WHERE user_id=2')
                cls.test_resume_id = q.fetchone()[0]
                q.execute("""CREATE TABLE IF NOT EXISTS `groups` (
                    group_id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                    group_name VARCHAR(255) NOT NULL,
                    group_description TEXT NOT NULL,
                    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""")
                q.execute("""CREATE TABLE IF NOT EXISTS group_users (
                    group_id INT NOT NULL,
                    user_id BIGINT UNSIGNED NOT NULL,
                    PRIMARY KEY(group_id,user_id), KEY group_users_user_idx(user_id),
                    CONSTRAINT group_users_group_fk FOREIGN KEY(group_id) REFERENCES `groups`(group_id) ON DELETE CASCADE,
                    CONSTRAINT group_users_user_fk FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""")
                from domain.roles.permissions import Permissions
                for permission in Permissions:
                    q.execute("INSERT INTO permission(permission_name) VALUES(%s) ON DUPLICATE KEY UPDATE permission_name=VALUES(permission_name)", (permission.value,))
                group_plan={1:['GroupRead','GroupWrite','GroupUpdate','GroupDelete','GroupMembers'],
                            2:['GroupRead'],3:['GroupRead','GroupWrite','GroupUpdate','GroupDelete','GroupMembers']}
                for role_id,names in group_plan.items():
                    for name in names:
                        q.execute("""INSERT INTO role_permission(role_id,permission_id)
                                     SELECT %s,permission_id FROM permission WHERE permission_name=%s
                                     ON DUPLICATE KEY UPDATE role_id=VALUES(role_id)""", (role_id, Permissions[name].value))
                cls.tokens = {}
                for uid in (1, 2, 3):
                    token = uuid.uuid4().hex
                    cls.tokens[uid] = token
                    q.execute('INSERT INTO users_sessions(user_session_id,user_id,expires_at) VALUES(%s,%s,%s)',
                              (token, uid, datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=1)))
            cls.conn.commit()
            with socket.socket() as s:
                s.bind(('127.0.0.1', 0))
                port = s.getsockname()[1]
            cls.base = 'http://127.0.0.1:' + str(port)
            env = dict(os.environ, PTAKTIKA_DB_NAME=cls.db)
            cls.log = open(ROOT / 'tests' / 'server.log', 'w', encoding='utf-8')
            cls.process = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'main:app', '--host', '127.0.0.1',
                                            '--port', str(port)], cwd=ROOT, env=env, stdout=cls.log, stderr=cls.log)
            for _ in range(100):
                try:
                    urllib.request.urlopen(cls.base + '/openapi.json', timeout=1).close()
                    break
                except OSError:
                    if cls.process.poll() is not None:
                        raise RuntimeError('Server failed: inspect tests/server.log')
                    time.sleep(0.1)
            else:
                raise RuntimeError('Server startup timeout')
        except Exception:
            cls.tearDownClass()
            raise

    @classmethod
    def tearDownClass(cls):
        if cls.process:
            cls.process.terminate()
            cls.process.wait(timeout=15)
        if hasattr(cls, 'log'):
            cls.log.close()
        with cls.conn.cursor() as q:
            q.execute('DROP DATABASE IF EXISTS `' + cls.db + '`')
        cls.conn.close()

    def call(self, method, path, data=None, uid=1, token=None):
        req = urllib.request.Request(self.base + path,
              data=json.dumps(data).encode() if data is not None else None, method=method)
        req.add_header('Content-Type', 'application/json')
        if token is not None or uid is not None:
            req.add_header('Cookie', 'session_id=' + (token if token is not None else self.tokens[uid]))
        try:
            resp = urllib.request.urlopen(req, timeout=15)
        except urllib.error.HTTPError as exc:
            resp = exc
        with resp:
            raw = resp.read()
            return resp.status, json.loads(raw) if raw else None

    def payload(self):
        return dict(first_name='Test', last_name='Account', login='test_' + uuid.uuid4().hex,
                    email='test@example.com', password='TestPassword123')

    def test_01_user_permissions(self):
        p = self.payload()
        for uid, expected in [(None, 401), (2, 403), (3, 403)]:
            for method, path, body in [('POST','/api/user/create_user',p),
                ('PUT','/api/user/update_user/999999',p), ('PATCH','/api/user/update_user/999999',{'first_name':'X'}),
                ('DELETE','/api/user/delete_user/999999',None)]:
                with self.subTest(uid=uid, method=method):
                    status, result = self.call(method,path,body,uid)
                    self.assertEqual(status,expected,result)
                    if expected == 403:
                        self.assertEqual(result['detail'],'У вас нет доступа к этому ресурсу')

    def test_02_admin_crud_sessions_and_hashes(self):
        p = self.payload()
        status, user = self.call('POST','/api/user/create_user',p)
        self.assertEqual(status,200,user)
        self.assertNotIn('password',user)
        uid = user['user_id']
        jar = CookieJar()
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
        req = urllib.request.Request(self.base+'/api/user/login',json.dumps({'login':p['login'],'password':p['password']}).encode(),{'Content-Type':'application/json'})
        with opener.open(req) as r:
            self.assertEqual(r.status,200)
        self.assertTrue(any(c.name=='session_id' for c in jar))
        status, changed = self.call('PUT',f'/api/user/update_user/{uid}',dict(p,first_name='Updated'))
        self.assertEqual(status,200,changed)
        status, changed = self.call('PATCH',f'/api/user/update_user/{uid}',{'last_name':'Patched'})
        self.assertEqual(changed['last_name'],'Patched')
        status, found = self.call('GET',f'/api/user/get_user_by_id/{uid}')
        self.assertEqual(found['first_name'],'Updated')
        status, duplicate = self.call('POST','/api/user/create_user',p)
        self.assertEqual(status,409,duplicate)
        self.assertEqual(self.call('DELETE',f'/api/user/delete_user/{uid}')[0],200)
        self.assertEqual(self.call('DELETE',f'/api/user/delete_user/{uid}')[0],404)
        self.assertEqual(self.call('GET','/api/cart/get_cart',token=next(iter(jar)).value)[0],401)

    def test_03_pagination(self):
        status, a = self.call('GET','/api/user/get_users?limit=2&page=1')
        _, b = self.call('GET','/api/user/get_users?limit=2&page=2')
        self.assertEqual(len(a['users']),2)
        self.assertTrue(set(x['user_id'] for x in a['users']).isdisjoint(x['user_id'] for x in b['users']))
        self.assertNotIn('password',json.dumps(a))
        self.assertEqual(self.call('GET','/api/user/get_users?limit=0')[0],422)

    def test_04_sessions_and_login(self):
        self.assertEqual(self.call('GET','/api/cart/get_cart',token='invalid')[0],401)
        token = uuid.uuid4().hex
        with self.conn.cursor() as q:
            q.execute('INSERT INTO users_sessions(user_session_id,user_id,expires_at) VALUES(%s,1,%s)',
                      (token,datetime.datetime.now(datetime.timezone.utc)-datetime.timedelta(days=1)))
        self.conn.commit()
        self.assertEqual(self.call('GET','/api/user/get_users',token=token)[0],401)
        self.assertEqual(self.call('POST','/api/user/login',{'login':'ivan_petrov','password':'wrong'},None)[0],401)

    def test_05_role_escalation_blocked(self):
        for uid in (None,2,3):
            expected=401 if uid is None else 403
            for method,path,body in [('POST','/api/role/assign_role_to_user',{'user_id':2,'role_id':1}),
                ('POST','/api/role/create_role',{'role_name':'x'}),
                ('PUT','/api/role/update_role/1',{'role_name':'x'}),('DELETE','/api/role/delete_role/1',None)]:
                with self.subTest(uid=uid,path=path):
                    self.assertEqual(self.call(method,path,body,uid)[0],expected)
        status, role=self.call('POST','/api/role/create_role',{'role_name':'temporary'})
        self.assertEqual(status,200)
        rid=role['role_id']
        self.assertEqual(self.call('POST','/api/role/assign_role_to_user',{'user_id':4,'role_id':rid})[0],200)
        self.assertEqual(self.call('PUT',f'/api/role/update_role/{rid}',{'role_name':'updated'})[0],200)
        self.assertEqual(self.call('DELETE',f'/api/role/delete_role/{rid}')[0],200)

    def test_06_products(self):
        p=dict(product_name='Test coffee',product_price=12.34,product_stock=2)
        for uid in (1,3):
            status, product=self.call('POST','/api/product/create_product',p,uid)
            self.assertEqual(status,200,product)
            pid=product['product_id']
            self.assertEqual(self.call('PUT',f'/api/product/update_product/{pid}',p,uid)[0],200)
            self.assertEqual(self.call('DELETE',f'/api/product/delete_product/{pid}',uid=uid)[0],200)
        self.assertEqual(self.call('POST','/api/product/create_product',p,2)[0],403)
        self.assertEqual(self.call('POST','/api/product/create_product',dict(p,product_price=-1))[0],422)
        self.assertEqual(self.call('POST','/api/product/create_product',dict(p,product_stock=-1))[0],422)
        status, products=self.call('GET','/api/product/get_products?name=%D0%BA%D0%BE%D1%84%D0%B5')
        self.assertEqual(status,200)
        self.assertEqual(len(products['products']),3)

    def test_07_cart_isolation(self):
        self.assertEqual(self.call('POST','/api/cart/add_to_cart',{'product_id':1,'count':-1})[0],422)
        self.assertEqual(self.call('POST','/api/cart/add_to_cart',{'product_id':999999,'count':1})[0],404)
        self.assertEqual(self.call('POST','/api/cart/add_to_cart',{'product_id':1,'count':2})[0],200)
        _, item=self.call('POST','/api/cart/add_to_cart',{'product_id':1,'count':3})
        self.assertEqual(item['count'],5)
        self.assertEqual(self.call('PUT','/api/cart/update_cart_item/1',{'count':7})[1]['count'],7)
        self.assertEqual(self.call('GET','/api/cart/get_cart',uid=2)[1]['cart'],[])
        self.assertEqual(self.call('DELETE','/api/cart/delete_from_cart/1',uid=2)[0],404)
        self.assertEqual(self.call('DELETE','/api/cart/delete_from_cart/1')[0],200)

    def test_08_concurrent_cart_additions(self):
        from concurrent.futures import ThreadPoolExecutor
        def add(_):
            return self.call('POST','/api/cart/add_to_cart',{'product_id':2,'count':1})[0]
        with ThreadPoolExecutor(max_workers=8) as pool:
            self.assertEqual(list(pool.map(add, range(12))), [200] * 12)
        cart=self.call('GET','/api/cart/get_cart')[1]['cart']
        self.assertEqual(next(i['count'] for i in cart if i['product_id']==2),12)
        self.assertEqual(self.call('DELETE','/api/cart/delete_from_cart/2')[0],200)

    def test_09_permissions_seed_and_role_link_schema(self):
        from domain.roles.permissions import Permissions
        expected = {permission.value for permission in Permissions}
        with self.conn.cursor() as q:
            q.execute('SELECT permission_name FROM permission')
            actual = {row[0] for row in q.fetchall()}
            self.assertEqual(actual, expected)
            q.execute('SHOW CREATE TABLE role_permission')
            ddl = q.fetchone()[1]
            self.assertIn('PRIMARY KEY (`role_id`,`permission_id`)', ddl)
            q.execute('''SELECT COUNT(*) FROM information_schema.KEY_COLUMN_USAGE
                         WHERE TABLE_SCHEMA=%s AND TABLE_NAME='role_permission'
                           AND REFERENCED_TABLE_NAME IN ('roles','permission')''',(self.db,))
            self.assertEqual(q.fetchone()[0],2)
            q.execute("""SELECT r.role_name, GROUP_CONCAT(p.permission_name ORDER BY p.permission_name)
                         FROM role_permission rp
                         JOIN roles r ON r.role_id = rp.role_id
                         JOIN permission p ON p.permission_id = rp.permission_id
                         GROUP BY r.role_id, r.role_name ORDER BY r.role_id""")
            links = {name: set(perms.split(',')) for name, perms in q.fetchall()}
            self.assertEqual(links, {'Administrator': {p.value for p in Permissions},
                                     'Moderator': {'user:read', 'menu:read', 'role:read',
                                                   'product:read', 'product:write', 'product:update',
                                                   'product:delete', 'cart:read', 'cart:write',
                                                   'cart:update', 'cart:delete', 'vacancy:read',
                                                   'vacancy:write', 'vacancy:update', 'vacancy:delete',
                                                   'vacancy:archive', 'vacancy:apply', 'group:read', 'group:write', 'group:update', 'group:delete', 'group:members', 'resume:read', 'resume:write', 'resume:update', 'resume:delete', 'file:read', 'file:write', 'car:read', 'car:write', 'car:update', 'car:delete'},
                                     'User': {'user:read', 'menu:read', 'role:read', 'product:read',
                                              'cart:read', 'cart:write', 'cart:update', 'cart:delete',
                                              'vacancy:read', 'vacancy:apply', 'group:read', 'resume:read', 'resume:write', 'resume:update', 'resume:delete', 'file:read', 'file:write', 'car:read'}})

    def test_10_menu_and_openapi(self):
        _, a=self.call('GET','/api/menu/get_menu_items_by_user/1')
        _, b=self.call('GET','/api/menu/get_menu_items_by_user/2',uid=2)
        self.assertEqual(len(a['menu_items']),5)
        self.assertEqual(len(b['menu_items']),1)
        status, m=self.call('POST','/api/menu/create_menu_item',{'menu_item_name':'Test menu'})
        self.assertEqual(status,200,m)
        mid=m['menu_item_id']
        self.assertEqual(self.call('PUT',f'/api/menu/update_menu_item/{mid}',{'menu_item_name':'Updated'})[0],200)
        self.assertEqual(self.call('DELETE',f'/api/menu/delete_menu_item/{mid}')[0],200)
        _, spec=self.call('GET','/openapi.json',uid=None)
        self.assertEqual(len(spec['paths']),62)
        self.assertIn('/api/chat/',spec['paths'])
        self.assertIn('/api/user-form/',spec['paths'])
        self.assertIn('/api/product-form/create',spec['paths'])
        self.assertIn('/api/product-form/update',spec['paths'])
        self.assertIn('/api/user/logout',spec['paths'])
        self.assertEqual(spec['paths']['/api/cart/update_cart_item/{product_id}']['put']['requestBody']['content']['application/json']['schema']['$ref'],'#/components/schemas/CartQuantity')


    def test_11_permissions_endpoints(self):
        # user:read governs reads; User and Moderator roles are seeded with it.
        for uid in (1, 2, 3):
            status, users = self.call('GET', '/api/user/get_users', uid=uid)
            self.assertEqual(status, 200, users)
            self.assertNotIn('password', json.dumps(users))
        status, _ = self.call('GET', '/api/user/get_user_by_id/1', uid=2)
        self.assertEqual(status, 200)
        self.assertEqual(self.call('GET', '/api/user/get_users', uid=None)[0], 401)

        # create/update/delete need user:write/user:update/user:delete.
        p = self.payload()
        self.assertEqual(self.call('POST', '/api/user/create_user', p, 2)[0], 403)
        self.assertEqual(self.call('PUT', '/api/user/update_user/999999', p, 3)[0], 403)
        self.assertEqual(self.call('PATCH', '/api/user/update_user/999999', {'first_name': 'X'}, 2)[0], 403)
        self.assertEqual(self.call('DELETE', '/api/user/delete_user/999999', uid=3)[0], 403)
        status, user = self.call('POST', '/api/user/create_user', p)
        self.assertEqual(status, 200, user)
        uid = user['user_id']
        self.assertEqual(self.call('PATCH', f'/api/user/update_user/{uid}', {'last_name': 'Ok'})[1]['last_name'], 'Ok')
        self.assertEqual(self.call('DELETE', f'/api/user/delete_user/{uid}')[0], 200)

        # Access follows role_permission links: revoking user:read from the User
        # role immediately turns reads into 403, restoring it returns 200.
        with self.conn.cursor() as q:
            q.execute("""DELETE rp FROM role_permission rp JOIN roles r ON r.role_id = rp.role_id
                         WHERE r.role_name = 'User' AND rp.permission_id =
                               (SELECT permission_id FROM permission WHERE permission_name = 'user:read')""")
        self.conn.commit()
        self.assertEqual(self.call('GET', '/api/user/get_users', uid=2)[0], 403)
        self.assertEqual(self.call('GET', '/api/user/get_user_by_id/1', uid=2)[0], 403)
        with self.conn.cursor() as q:
            q.execute("""INSERT INTO role_permission (role_id, permission_id)
                         SELECT r.role_id, p.permission_id FROM roles r, permission p
                         WHERE r.role_name = 'User' AND p.permission_name = 'user:read'""")
        self.conn.commit()
        self.assertEqual(self.call('GET', '/api/user/get_users', uid=2)[0], 200)

        # Same for the Administrator role and user:delete.
        with self.conn.cursor() as q:
            q.execute("""DELETE rp FROM role_permission rp JOIN roles r ON r.role_id = rp.role_id
                         WHERE r.role_name = 'Administrator' AND rp.permission_id =
                               (SELECT permission_id FROM permission WHERE permission_name = 'user:delete')""")
        self.conn.commit()
        self.assertEqual(self.call('DELETE', '/api/user/delete_user/999999')[0], 403)
        with self.conn.cursor() as q:
            q.execute("""INSERT INTO role_permission (role_id, permission_id)
                         SELECT r.role_id, p.permission_id FROM roles r, permission p
                         WHERE r.role_name = 'Administrator' AND p.permission_name = 'user:delete'""")
        self.conn.commit()
        self.assertEqual(self.call('DELETE', '/api/user/delete_user/999999')[0], 404)


    def test_12_section_permissions(self):
        # menu:read governs menu reads for every authenticated role;
        # menu writes are Administrator-only now (previously unprotected).
        for uid in (1, 2, 3):
            self.assertEqual(self.call('GET', '/api/menu/get_menu_items', uid=uid)[0], 200)
        status, item = self.call('POST', '/api/menu/create_menu_item', {'menu_item_name': 'Perm menu'})
        self.assertEqual(status, 200, item)
        mid = item['menu_item_id']
        self.assertEqual(self.call('PUT', f'/api/menu/update_menu_item/{mid}',
                                   {'menu_item_name': 'Perm menu 2'}, uid=2)[0], 403)
        self.assertEqual(self.call('DELETE', f'/api/menu/delete_menu_item/{mid}', uid=3)[0], 403)
        self.assertEqual(self.call('PUT', f'/api/menu/update_menu_item/{mid}',
                                   {'menu_item_name': 'Perm menu 3'})[1]['menu_item_name'], 'Perm menu 3')
        self.assertEqual(self.call('DELETE', f'/api/menu/delete_menu_item/{mid}')[0], 200)

        # role:read for everyone, role writes for Administrator only.
        for uid in (2, 3):
            self.assertEqual(self.call('GET', '/api/role/get_roles', uid=uid)[0], 200)
        status, role = self.call('POST', '/api/role/create_role', {'role_name': 'perm_check'})
        self.assertEqual(status, 200, role)
        rid = role['role_id']
        self.assertEqual(self.call('PUT', f'/api/role/update_role/{rid}', {'role_name': 'perm_check2'}, uid=2)[0], 403)
        self.assertEqual(self.call('PUT', f'/api/role/update_role/{rid}', {'role_name': 'perm_check2'})[1]['role_name'],
                         'perm_check2')
        self.assertEqual(self.call('DELETE', f'/api/role/delete_role/{rid}')[0], 200)

        # product:read for everyone; writes for Administrator and Moderator.
        for uid in (2, 3):
            self.assertEqual(self.call('GET', '/api/product/get_products', uid=uid)[0], 200)

        # cart permissions are self-service for every role.
        for uid in (2, 3):
            self.assertEqual(self.call('POST', '/api/cart/add_to_cart', {'product_id': 3, 'count': 1}, uid=uid)[0], 200)
            self.assertEqual(self.call('GET', '/api/cart/get_cart', uid=uid)[0], 200)
            self.assertEqual(self.call('PUT', '/api/cart/update_cart_item/3', {'count': 2}, uid=uid)[0], 200)
            self.assertEqual(self.call('DELETE', '/api/cart/delete_from_cart/3', uid=uid)[0], 200)

        # Anonymous access stays 401 everywhere.
        for method, path, body in [('GET', '/api/menu/get_menu_items', None), ('POST', '/api/menu/create_menu_item', {'menu_item_name': 'x'}),
                                   ('GET', '/api/role/get_roles', None), ('GET', '/api/product/get_products', None),
                                   ('GET', '/api/cart/get_cart', None)]:
            self.assertEqual(self.call(method, path, body, uid=None)[0], 401)

        # Cart isolation: user 2 still has no items after user 3 cleaned up.
        self.assertEqual(self.call('GET', '/api/cart/get_cart', uid=2)[1]['cart'], [])


    def test_13_chat_websocket(self):
        import asyncio
        import websockets
        ws_url = self.base.replace('http://', 'ws://') + '/api/chat/ws/'

        async def scenario():
            async with websockets.connect(ws_url + '101') as c1, \
                       websockets.connect(ws_url + '102') as c2:
                await c1.send('hello')
                self.assertEqual(await asyncio.wait_for(c1.recv(), 10), 'You wrote: hello')
                self.assertEqual(await asyncio.wait_for(c1.recv(), 10), 'Client #101 says: hello')
                self.assertEqual(await asyncio.wait_for(c2.recv(), 10), 'Client #101 says: hello')
                await c2.send('hi')
                self.assertEqual(await asyncio.wait_for(c2.recv(), 10), 'You wrote: hi')
                self.assertEqual(await asyncio.wait_for(c2.recv(), 10), 'Client #102 says: hi')
                self.assertEqual(await asyncio.wait_for(c1.recv(), 10), 'Client #102 says: hi')
                # c1 disconnects while c2 stays connected: the server must
                # broadcast the "left the chat" notice to the remaining client.
                await c1.close()
                self.assertEqual(await asyncio.wait_for(c2.recv(), 10), 'Client #101 left the chat')

        asyncio.run(scenario())
        with urllib.request.urlopen(self.base + '/api/chat/', timeout=15) as page:
            self.assertEqual(page.status, 200)
            self.assertIn('WebSocket Chat', page.read().decode())


    def test_14_user_creation_form(self):
        # HTML page is available without a session; API remains permission-guarded.
        with urllib.request.urlopen(self.base + '/api/user-form/', timeout=15) as page:
            self.assertEqual(page.status, 200)
            html = page.read().decode()
            self.assertIn('Создание пользователя', html)
            self.assertIn("fetch('/api/user/create_user'", html)
            self.assertIn("fetch('/api/user/login'", html)

        payload = self.payload()
        status, denied = self.call('POST', '/api/user/create_user', payload, uid=2)
        self.assertEqual(status, 403, denied)
        status, created = self.call('POST', '/api/user/create_user', payload, uid=1)
        self.assertEqual(status, 200, created)
        uid = created['user_id']
        self.assertEqual(self.call('DELETE', f'/api/user/delete_user/{uid}', uid=1)[0], 200)

        # Logout revokes the session and clears its cookie.
        token = uuid.uuid4().hex
        with self.conn.cursor() as q:
            q.execute('INSERT INTO users_sessions(user_session_id,user_id,expires_at) VALUES(%s,1,%s)',
                      (token,datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(hours=1)))
        self.conn.commit()
        self.assertEqual(self.call('POST', '/api/user/logout', token=token)[0], 200)
        self.assertEqual(self.call('GET', '/api/user/get_users', token=token)[0], 401)


    def test_15_vacancies(self):
        # Read access is available to every authenticated role.
        for uid in (1, 2, 3):
            self.assertEqual(self.call('GET', '/api/vacancy/get_vacancies', uid=uid)[0], 200)
        self.assertEqual(self.call('GET', '/api/vacancy/get_vacancies', uid=None)[0], 401)
        self.assertEqual(self.call('POST', '/api/vacancy/create_vacancy', {
            'vacancy_title': 'Denied', 'vacancy_description': 'x', 'vacancy_topic': 'it'
        }, uid=2)[0], 403)

        # Moderator is allowed by vacancy permissions to create/update/archive/delete.
        payload = {'vacancy_title': 'Python developer', 'vacancy_description': 'FastAPI role',
                   'vacancy_topic': 'it', 'vacancy_salary_min': '1000.00',
                   'vacancy_salary_max': '2000.00', 'vacancy_location': 'Moscow'}
        status, vacancy = self.call('POST', '/api/vacancy/create_vacancy', payload, uid=3)
        self.assertEqual(status, 201, vacancy)
        vacancy_id = vacancy['vacancy_id']
        self.assertEqual(vacancy['vacancy_is_archived'], 0)

        # Topic filter and pagination.
        status, result = self.call('GET', '/api/vacancy/get_vacancies?topic=it&page=1&limit=1', uid=2)
        self.assertEqual(status, 200)
        self.assertEqual(len(result['vacancies']), 1)
        self.assertEqual(result['vacancies'][0]['vacancy_topic'], 'it')
        self.assertEqual(result['page'], 1)
        self.assertEqual(self.call('GET', '/api/vacancy/get_vacancies?page=0')[0], 422)

        updated_payload = dict(payload, vacancy_title='Senior Python developer')
        status, updated = self.call('PUT', f'/api/vacancy/update_vacancy/{vacancy_id}', updated_payload, uid=3)
        self.assertEqual(status, 200, updated)
        self.assertEqual(updated['vacancy_title'], 'Senior Python developer')

        # Archiving hides the entry by default but allows include_archived=true.
        status, archived = self.call('POST', f'/api/vacancy/archive_vacancy/{vacancy_id}', uid=3)
        self.assertEqual(status, 200, archived)
        self.assertEqual(self.call('GET', '/api/vacancy/get_vacancies?topic=it')[1]['vacancies'], [])
        status, archived_list = self.call('GET', '/api/vacancy/get_vacancies?topic=it&include_archived=true')
        self.assertEqual(len(archived_list['vacancies']), 1)
        self.assertEqual(archived_list['vacancies'][0]['vacancy_is_archived'], 1)
        self.assertEqual(self.call('POST', f'/api/vacancy/archive_vacancy/{vacancy_id}', uid=3)[0], 404)
        self.assertEqual(self.call('PUT', f'/api/vacancy/update_vacancy/{vacancy_id}', updated_payload, uid=2)[0], 403)
        self.assertEqual(self.call('DELETE', f'/api/vacancy/delete_vacancy/{vacancy_id}', uid=3)[0], 200)
        self.assertEqual(self.call('GET', f'/api/vacancy/get_vacancy_by_id/{vacancy_id}')[0], 404)

        # Application: User applies to an Administrator-owned vacancy.
        apply_payload = dict(payload, vacancy_title='Backend application target')
        status, owned = self.call('POST', '/api/vacancy/create_vacancy', apply_payload, uid=1)
        self.assertEqual(status, 201, owned)
        owned_id = owned['vacancy_id']
        status, application = self.call('POST', f'/api/vacancy/apply/{owned_id}', {'resume_id': self.test_resume_id}, uid=2)
        self.assertEqual(status, 201, application)
        self.assertEqual(application['status'], 'applied')
        self.assertEqual(application['email_status'], 'not_configured')
        self.assertEqual(self.call('POST', f'/api/vacancy/apply/{owned_id}', {'resume_id': self.test_resume_id}, uid=2)[0], 409)
        status, mine = self.call('GET', '/api/vacancy/my_applications', uid=2)
        self.assertEqual(status, 200, mine)
        self.assertTrue(any(item['vacancy_id'] == owned_id for item in mine['applications']))
        self.assertEqual(self.call('POST', f'/api/vacancy/apply/{owned_id}', {'resume_id': self.test_resume_id}, uid=1)[0], 400)
        self.assertEqual(self.call('DELETE', f'/api/vacancy/delete_vacancy/{owned_id}', uid=1)[0], 200)

        # Without SMTP credentials the saved application reports a safe status.
        status, owned = self.call('POST', '/api/vacancy/create_vacancy', apply_payload, uid=1)
        self.assertEqual(status, 201)
        status, saved = self.call('POST', f'/api/vacancy/apply/{owned["vacancy_id"]}', {'resume_id': self.test_resume_id}, uid=2)
        self.assertEqual(status, 201, saved)
        self.assertEqual(saved['email_status'], 'not_configured')
        self.assertEqual(self.call('DELETE', f'/api/vacancy/delete_vacancy/{owned["vacancy_id"]}', uid=1)[0], 200)

        # Build EmailMessage and exercise smtplib through a local mock; no network.
        import os
        from unittest.mock import patch
        from application.services.email_service import send_vacancy_application_notification
        class FakeSmtp:
            def __init__(self, *args, **kwargs): self.messages = []
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def send_message(self, message): self.messages.append(message)
        with patch.dict(os.environ, {'SMTP_HOST':'mock.local','SMTP_FROM':'owner@example.com', 'SMTP_USE_SSL':'true'}, clear=False):
            with patch('application.services.email_service.smtplib.SMTP_SSL', FakeSmtp):
                self.assertEqual(send_vacancy_application_notification(
                    recipient='owner@example.com', applicant_user_id=2,
                    applicant_login='maria_smirnova', vacancy_title='Backend', resume_url='/api/resume/1'), 'sent')

    def test_19_file_upload_and_list(self):
        import io
        from http.client import HTTPConnection
        # urllib multipart body; endpoint is standard HTTP POST, not WebSocket.
        boundary = '----PtaktikaBoundary'
        content = b'hello file content'
        body = (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="hello.txt"\r\n'
                'Content-Type: text/plain\r\n\r\n').encode() + content + f'\r\n--{boundary}--\r\n'.encode()
        request = urllib.request.Request(self.base + '/api/file/upload', data=body, method='POST',
            headers={'Content-Type': f'multipart/form-data; boundary={boundary}',
                     'Cookie': 'session_id=' + self.tokens[2]})
        with urllib.request.urlopen(request, timeout=15) as response:
            self.assertEqual(response.status, 201)
            uploaded = json.loads(response.read().decode())
        self.assertEqual(uploaded['file_name'], 'hello.txt')
        self.assertEqual(uploaded['user_id'], 2)
        status, listing = self.call('GET', '/api/file/list', uid=2)
        self.assertEqual(status, 200)
        self.assertTrue(any(item['file_id'] == uploaded['file_id'] for item in listing['files']))
        status, other = self.call('GET', '/api/file/list', uid=3)
        self.assertEqual(status, 200)
        self.assertFalse(any(item['file_id'] == uploaded['file_id'] for item in other['files']))
        self.assertEqual(self.call('GET', '/api/file/list', uid=None)[0], 401)
        self.assertEqual(self.call('POST', '/api/file/upload', None, uid=None)[0], 401)

    def test_18_group_member_export(self):
        status, group = self.call('POST', '/api/group/create_group',
                                  {'group_name':'Export team','group_description':'JSON'}, uid=3)
        self.assertEqual(status, 201, group)
        gid = group['group_id']
        self.assertEqual(self.call('PUT', f'/api/group/update_group_members/{gid}',
                                   {'user_ids':[1,2]}, uid=3)[0], 200)
        request = urllib.request.Request(self.base + f'/api/group/export/{gid}',
                                         headers={'Cookie':'session_id='+self.tokens[2]})
        with urllib.request.urlopen(request, timeout=15) as response:
            self.assertEqual(response.status, 200)
            self.assertIn('attachment', response.headers.get('Content-Disposition', ''))
            self.assertIn(f'group_{gid}_users.json', response.headers.get('Content-Disposition', ''))
            payload = json.loads(response.read().decode())
        self.assertEqual([u['user_id'] for u in payload['users']], [1, 2])
        self.assertEqual(set(payload['users'][0]),
                         {'user_id','user_first_name','user_last_name','user_login','user_email'})
        self.assertEqual(self.call('GET', '/api/group/export/999999', uid=2)[0], 404)
        self.assertEqual(self.call('GET', f'/api/group/export/{gid}', uid=None)[0], 401)
        self.assertEqual(self.call('DELETE', f'/api/group/delete_group/{gid}', uid=3)[0], 200)

    def test_17_groups(self):
        status, group = self.call('POST', '/api/group/create_group',
                                  {'group_name':'Backend team','group_description':'API team'}, uid=3)
        self.assertEqual(status, 201, group)
        gid = group['group_id']
        self.assertEqual(self.call('GET', '/api/group/get_groups', uid=2)[0], 200)
        status, detail = self.call('GET', f'/api/group/get_group/{gid}', uid=2)
        self.assertEqual(status, 200); self.assertEqual(detail['user_ids'], [])
        status, detail = self.call('PUT', f'/api/group/update_group/{gid}',
                                   {'group_name':'Updated team','group_description':'Updated'}, uid=3)
        self.assertEqual(status, 200); self.assertEqual(detail['group_name'], 'Updated team')
        status, members = self.call('PUT', f'/api/group/update_group_members/{gid}', {'user_ids':[1,2]}, uid=3)
        self.assertEqual(status, 200); self.assertEqual(members['user_ids'], [1,2])
        self.assertEqual(self.call('PUT', f'/api/group/update_group_members/{gid}', {'user_ids':[999999]}, uid=3)[0], 404)
        self.assertEqual(self.call('PUT', f'/api/group/update_group/{gid}', {'group_name':'x','group_description':'x'}, uid=2)[0], 403)
        self.assertEqual(self.call('DELETE', f'/api/group/delete_group/{gid}', uid=2)[0], 403)
        self.assertEqual(self.call('DELETE', f'/api/group/delete_group/{gid}', uid=3)[0], 200)
        self.assertEqual(self.call('GET', f'/api/group/get_group/{gid}', uid=1)[0], 404)

    def test_16_resumes_and_application_resume_required(self):
        resume = {
            'full_name': 'Ivan Petrov', 'phone': '+79990000001',
            'email': 'ivan.petrov@example.com',
            'work_experience': [{'period': '2020-2024', 'position': 'Developer', 'responsibilities': 'API'}],
            'skills': ['Python', 'FastAPI']
        }
        status, created = self.call('POST', '/api/resume/create', resume, uid=1)
        self.assertEqual(status, 201, created)
        rid = created['resume_id']
        self.assertEqual(self.call('POST', '/api/resume/create', resume, uid=1)[0], 409)
        self.assertEqual(self.call('GET', '/api/resume/all', uid=2)[0], 200)
        self.assertEqual(self.call('GET', f'/api/resume/{rid}', uid=2)[1]['full_name'], 'Ivan Petrov')
        changed = dict(resume, full_name='Ivan Updated')
        self.assertEqual(self.call('PUT', f'/api/resume/{rid}', changed, uid=2)[0], 404)
        self.assertEqual(self.call('PUT', f'/api/resume/{rid}', changed, uid=1)[1]['full_name'], 'Ivan Updated')
        # Applying without resume_id is rejected by validation.
        payload = {'vacancy_title': 'Resume target', 'vacancy_description': 'Backend', 'vacancy_topic': 'it'}
        status, owned = self.call('POST', '/api/vacancy/create_vacancy', payload, uid=1)
        self.assertEqual(status, 201)
        self.assertEqual(self.call('POST', f'/api/vacancy/apply/{owned["vacancy_id"]}', uid=2)[0], 422)
        # Applicant must own the resume id.
        self.assertEqual(self.call('POST', f'/api/vacancy/apply/{owned["vacancy_id"]}', {'resume_id': rid}, uid=2)[0], 404)
        self.assertEqual(self.call('POST', f'/api/vacancy/apply/{owned["vacancy_id"]}', {'resume_id': self.test_resume_id}, uid=2)[0], 201)
        self.assertEqual(self.call('DELETE', f'/api/resume/{rid}', uid=2)[0], 404)
        self.assertEqual(self.call('DELETE', f'/api/resume/{rid}', uid=1)[0], 200)
        self.assertEqual(self.call('DELETE', f'/api/vacancy/delete_vacancy/{owned["vacancy_id"]}', uid=1)[0], 200)

    def test_16_product_forms(self):
        with urllib.request.urlopen(self.base + '/api/product-form/create', timeout=15) as page:
            self.assertEqual(page.status, 200)
            html = page.read().decode()
            self.assertIn('Создание товара в каталоге', html)
            self.assertIn("fetch('/api/product/create_product'", html)
            self.assertIn("fetch('/api/user/login'", html)
        with urllib.request.urlopen(self.base + '/api/product-form/update', timeout=15) as page:
            self.assertEqual(page.status, 200)
            html = page.read().decode()
            self.assertIn('Обновление товара в каталоге', html)
            self.assertIn("fetch('/api/product/get_products'", html)
            self.assertIn("/api/product/update_product/${productId}", html)

        payload = {'product_name': 'Form-created coffee', 'product_price': 12.50,
                   'product_stock': 4, 'product_is_available': True}
        status, denied = self.call('POST', '/api/product/create_product', payload, uid=2)
        self.assertEqual(status, 403, denied)
        status, created = self.call('POST', '/api/product/create_product', payload, uid=1)
        self.assertEqual(status, 200, created)
        product_id = created['product_id']
        updated_payload = dict(payload, product_name='Form-updated coffee', product_stock=7)
        status, updated = self.call('PUT', f'/api/product/update_product/{product_id}', updated_payload, uid=1)
        self.assertEqual(status, 200, updated)
        self.assertEqual(updated['product_name'], 'Form-updated coffee')
        self.assertEqual(updated['product_stock'], 7)
        self.assertEqual(self.call('DELETE', f'/api/product/delete_product/{product_id}', uid=1)[0], 200)


    def test_20_file_links_uuid_and_download_counter(self):
        import io
        from urllib.parse import urlsplit
        boundary = '----PtaktikaLinks' + uuid.uuid4().hex
        payload = b'UUID link content: first and permanent copies'
        body = (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="links-test.txt"\r\n'
                'Content-Type: text/plain\r\n\r\n').encode() + payload + f'\r\n--{boundary}--\r\n'.encode()
        request = urllib.request.Request(self.base + '/api/file/upload', data=body, method='POST',
            headers={'Content-Type': f'multipart/form-data; boundary={boundary}',
                     'Cookie': 'session_id=' + self.tokens[2]})
        with urllib.request.urlopen(request, timeout=15) as response:
            uploaded = json.loads(response.read().decode())
        file_id = uploaded['file_id']
        try:
            # Only authenticated owner may generate a link.
            self.assertEqual(self.call('POST', f'/api/file/create_one_time_link/{file_id}', uid=None)[0], 401)
            self.assertEqual(self.call('POST', f'/api/file/create_one_time_link/{file_id}', uid=3)[0], 404)
            status, one_link = self.call('POST', f'/api/file/create_one_time_link/{file_id}', uid=2)
            self.assertEqual(status, 200, one_link)
            self.assertEqual(set(one_link), {'url'})
            self.assertIn('/api/file/download/', one_link['url'])
            self.assertEqual(urlsplit(one_link['url']).path.rsplit('/', 1)[0], '/api/file/download')
            with urllib.request.urlopen(one_link['url'], timeout=15) as response:
                self.assertEqual(response.status, 200)
                self.assertEqual(response.read(), payload)
                self.assertIn('attachment', response.headers.get('Content-Disposition', ''))
            with self.assertRaises(urllib.error.HTTPError) as used:
                urllib.request.urlopen(one_link['url'], timeout=15)
            self.assertEqual(used.exception.code, 410)
            with self.conn.cursor() as q:
                q.execute('SELECT download_count, one_time, used_at FROM file_links WHERE file_id=%s AND one_time=1', (file_id,))
                one_row = q.fetchone()
            self.assertEqual(one_row[0], 1)
            self.assertIsNotNone(one_row[2])

            status, permanent = self.call('POST', f'/api/file/create_permanent_link/{file_id}', uid=2)
            self.assertEqual(status, 200, permanent)
            self.assertIn('/api/file/download/', permanent['url'])
            for _ in range(2):
                with urllib.request.urlopen(permanent['url'], timeout=15) as response:
                    self.assertEqual(response.read(), payload)
            with self.conn.cursor() as q:
                q.execute('SELECT download_count FROM file_links WHERE file_id=%s AND one_time=0', (file_id,))
                self.assertEqual(q.fetchone()[0], 2)
            self.assertEqual(self.call('GET', '/api/file/download/not-a-uuid', uid=None)[0], 404)
        finally:
            with self.conn.cursor() as q:
                q.execute('DELETE FROM user_files WHERE file_id=%s', (file_id,))
            self.conn.commit()
            path = ROOT / uploaded['file_path']
            path.unlink(missing_ok=True)


    def test_21_file_management_links_and_expiry(self):
        from urllib.parse import urlsplit
        boundary = '----PtaktikaManage' + uuid.uuid4().hex
        content = b'file management and expiry content'
        body = (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="manage.txt"\r\n'
                'Content-Type: text/plain\r\n\r\n').encode() + content + f'\r\n--{boundary}--\r\n'.encode()
        request = urllib.request.Request(self.base + '/api/file/upload', data=body, method='POST',
            headers={'Content-Type': f'multipart/form-data; boundary={boundary}',
                     'Cookie': 'session_id=' + self.tokens[2]})
        with urllib.request.urlopen(request, timeout=15) as response:
            uploaded = json.loads(response.read().decode())
        file_id = uploaded['file_id']

        def download(url, expect=200):
            try:
                with urllib.request.urlopen(url, timeout=15) as r:
                    self.assertEqual(r.status, expect)
                    return r.read()
            except urllib.error.HTTPError as e:
                self.assertEqual(e.code, expect)
                return None

        def link_row(link_uuid):
            with self.conn.cursor() as q:
                q.execute('SELECT link_id FROM file_links WHERE link_uuid=%s', (link_uuid,))
                return q.fetchone()

        try:
            # Expiring link is downloadable until the expires_at timestamp.
            status, timed = self.call('POST', f'/api/file/create_expiring_link/{file_id}?expires_in_minutes=60', uid=2)
            self.assertEqual(status, 200, timed)
            self.assertIn('expires_at', timed)
            timed_uuid = urlsplit(timed['url']).path.rsplit('/', 1)[-1]
            self.assertEqual(download(timed['url']), content)
            status, timed_list = self.call('GET', f'/api/file/get_links?file_id={file_id}&link_type=timed', uid=2)
            self.assertEqual(status, 200)
            self.assertTrue(any(item['link_uuid'] == timed_uuid for item in timed_list['links']))
            with self.conn.cursor() as q:
                q.execute('UPDATE file_links SET expires_at=DATE_SUB(NOW(), INTERVAL 1 MINUTE) WHERE link_uuid=%s', (timed_uuid,))
            self.conn.commit()
            self.assertEqual(download(timed['url'], 410), None)
            status, expired = self.call('GET', f'/api/file/get_links?file_id={file_id}&link_type=expired', uid=2)
            self.assertTrue(any(item['link_uuid'] == timed_uuid for item in expired['links']))

            # One-time link becomes "expired_one_time" after one download.
            status, one = self.call('POST', f'/api/file/create_one_time_link/{file_id}', uid=2)
            self.assertEqual(status, 200, one)
            one_uuid = urlsplit(one['url']).path.rsplit('/', 1)[-1]
            self.assertEqual(download(one['url']), content)
            self.assertEqual(download(one['url'], 410), None)
            status, used = self.call('GET', f'/api/file/get_links?file_id={file_id}&link_type=expired_one_time', uid=2)
            self.assertEqual(status, 200)
            self.assertTrue(any(item['link_uuid'] == one_uuid for item in used['links']))

            # Permanent link remains active and can be deleted separately.
            status, permanent = self.call('POST', f'/api/file/create_permanent_link/{file_id}', uid=2)
            permanent_uuid = urlsplit(permanent['url']).path.rsplit('/', 1)[-1]
            self.assertEqual(download(permanent['url']), content)
            status, permanent_list = self.call('GET', f'/api/file/get_links?file_id={file_id}&link_type=permanent', uid=2)
            self.assertTrue(any(item['link_uuid'] == permanent_uuid for item in permanent_list['links']))
            link_id = link_row(permanent_uuid)[0]
            self.assertEqual(self.call('DELETE', f'/api/file/delete_link/{link_id}', uid=3)[0], 404)
            self.assertEqual(self.call('DELETE', f'/api/file/delete_link/{link_id}', uid=2)[0], 200)
            self.assertEqual(download(permanent['url'], 404), None)
            self.assertEqual(self.call('DELETE', f'/api/file/delete_links/{file_id}', uid=2)[1]['deleted'], 2)
            self.assertEqual(self.call('GET', f'/api/file/get_links?file_id={file_id}', uid=2)[1]['links'], [])
            self.assertEqual(self.call('GET', '/api/file/get_links?link_type=invalid', uid=2)[0], 400)

            # Deleting a file removes DB row, physical file and links through FK cascade.
            status, extra = self.call('POST', f'/api/file/create_permanent_link/{file_id}', uid=2)
            self.assertEqual(status, 200, extra)
            self.assertEqual(self.call('DELETE', f'/api/file/delete_file/{file_id}', uid=None)[0], 401)
            self.assertEqual(self.call('DELETE', f'/api/file/delete_file/{file_id}', uid=3)[0], 404)
            self.assertEqual(self.call('DELETE', f'/api/file/delete_file/{file_id}', uid=2)[0], 200)
            self.assertFalse((ROOT / uploaded['file_path']).exists())
            self.assertEqual(self.call('GET', f'/api/file/get_links?file_id={file_id}', uid=2)[1]['links'], [])
            self.assertEqual(self.call('DELETE', f'/api/file/delete_file/{file_id}', uid=2)[0], 404)
        finally:
            with self.conn.cursor() as q:
                q.execute('DELETE FROM user_files WHERE file_id=%s', (file_id,))
            self.conn.commit()
            (ROOT / uploaded['file_path']).unlink(missing_ok=True)


    def test_22_cars_crud(self):
        payload = {
            'car_brand': 'Toyota', 'car_model': 'Camry', 'car_year': 2023,
            'car_color': 'Чёрный', 'car_price': 2500000.00,
            'car_mileage': 12000, 'car_description': 'Учебный автомобиль',
            'car_is_available': True,
        }
        self.assertEqual(self.call('GET', '/api/car/get_cars', uid=None)[0], 401)
        self.assertEqual(self.call('POST', '/api/car/create_car', payload, uid=2)[0], 403)
        status, car = self.call('POST', '/api/car/create_car', payload, uid=1)
        self.assertEqual(status, 201, car)
        car_id = car['car_id']
        self.assertEqual(car['car_brand'], 'Toyota')
        self.assertEqual(car['car_model'], 'Camry')
        self.assertEqual(car['car_year'], 2023)

        status, listing = self.call('GET', '/api/car/get_cars', uid=2)
        self.assertEqual(status, 200)
        self.assertTrue(any(item['car_id'] == car_id for item in listing['cars']))
        status, detail = self.call('GET', f'/api/car/get_car/{car_id}', uid=2)
        self.assertEqual(status, 200)
        self.assertEqual(detail['car_model'], 'Camry')
        self.assertEqual(self.call('GET', '/api/car/get_car/999999', uid=2)[0], 404)

        changed = dict(payload, car_brand='BMW', car_model='X5', car_year=2024,
                       car_price=4200000.50, car_is_available=False)
        self.assertEqual(self.call('PUT', f'/api/car/update_car/{car_id}', changed, uid=2)[0], 403)
        status, updated = self.call('PUT', f'/api/car/update_car/{car_id}', changed, uid=3)
        self.assertEqual(status, 200, updated)
        self.assertEqual(updated['car_brand'], 'BMW')
        self.assertEqual(updated['car_model'], 'X5')
        self.assertEqual(updated['car_year'], 2024)
        self.assertFalse(updated['car_is_available'])
        self.assertEqual(self.call('PUT', '/api/car/update_car/999999', changed, uid=1)[0], 404)
        self.assertEqual(self.call('POST', '/api/car/create_car',
                                   dict(payload, car_year=1700), uid=1)[0], 422)

        self.assertEqual(self.call('DELETE', f'/api/car/delete_car/{car_id}', uid=2)[0], 403)
        self.assertEqual(self.call('DELETE', f'/api/car/delete_car/{car_id}', uid=1)[0], 200)
        self.assertEqual(self.call('GET', f'/api/car/get_car/{car_id}', uid=2)[0], 404)
        self.assertEqual(self.call('DELETE', f'/api/car/delete_car/{car_id}', uid=1)[0], 404)


if __name__ == '__main__':
    unittest.main()
