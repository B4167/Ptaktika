# Ptaktika — учебный API магазина кофе

Python 3.11, FastAPI, MySQL 8. Проект содержит пользователей, сессии, роли, меню, каталог, корзину и чат по WebSocket.

## Структура

- `domain/user/roles.py` — enum UserRoles с id ролей из базы.
- `domain/roles/permissions.py` — enum Permissions: права всех разделов (user/menu/role/product/cart).
- `database/permissions.sql` — создание permission и role_permission с начальными данными.
- `database/schema.sql` также содержит обе таблицы разрешений.
- `application/services/` — операции с пользователями, сессиями, ролями, меню, товарами и корзиной.
- `infrastructure/db/` — подключение MySQL и пример локальной конфигурации.
- `interfaces/api/` — маршруты, модели запросов и Depends-проверки (require_role, require_permission); `chat_router.py` — WebSocket чат, `product_form_router.py` — формы товаров, `vacancy_router.py` — вакансии.
- `database/schema.sql` — структура десяти таблиц без строковых данных.
- `tests/test_api.py` — интеграционные проверки на отдельной временной БД.
- `docs/REPORT.md` — отчёт об исправлениях и проверках.
- `web.config` — запуск через IIS HttpPlatformHandler; путь Python необходимо настроить.

## Запуск в PowerShell

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item infrastructure/db/mysql_local.example.py infrastructure/db/mysql_local.py
# Укажите свои реквизиты MySQL в mysql_local.py.
.\venv\Scripts\python.exe -m uvicorn main:app --reload
```

Swagger: http://127.0.0.1:8000/docs

Форма создания пользователя (вход и форма): http://127.0.0.1:8000/api/user-form/
Для успешного создания войдите пользователем с `user:write` (Administrator в учебной базе).
Форма вызывает существующий `POST /api/user/create_user`; проверка прав на сервере сохраняется.

Чат по WebSocket: http://127.0.0.1:8000/api/chat/ — страница из документации
FastAPI (ConnectionManager, broadcast, WebSocketDisconnect). Откройте её в
нескольких вкладках: сообщения рассылаются всем клиентам, при закрытии
вкладки остальные получают «Client #N left the chat».

Создайте БД `ptaktika` и импортируйте полный SQL-бэкап из пакета для сдачи через MySQL Workbench → Data Import либо mysql client:

```sql
SOURCE C:/path/to/Ptaktika_backup.sql;
```

**Полный бэкап пересоздаёт ptaktika.** Для пустой базы можно применить database/schema.sql, но он не содержит строк данных. Публичный GitHub содержит только схему: реквизиты MySQL, полные дампы и действующие сессии в Git не публикуются. Исходный архив для преподавателя дополнительно содержит локальную конфигурацию для совместимости с предыдущими заданиями.

## Загрузка файлов пользователя

- POST `/api/file/upload` — multipart/form-data UploadFile, сохраняет файл в `storage/uploads` и метаданные в user_files;
- GET `/api/file/list` — список файлов текущего авторизованного пользователя.

Таблица user_files содержит file_id, file_name, file_path, user_id и FK на users. Доступ защищён file:read/file:write, текущий user_id берётся из session cookie, поэтому пользователи не видят чужие файлы.

## UUID-ссылки на скачанные файлы

- POST `/api/file/create_one_time_link/{file_id}` — владелец создаёт одноразовую UUID-ссылку; возвращает `{ "url": "..." }`.
- POST `/api/file/create_permanent_link/{file_id}` — владелец создаёт постоянную UUID-ссылку; возвращает `{ "url": "..." }`.
- GET `/api/file/download/{link_uuid}` — скачивает файл по UUID. Одноразовая ссылка после первого успешного скачивания возвращает 410; постоянная можно скачивать повторно.

Ссылки и счётчик `download_count` хранятся в `file_links` с FK на `user_files`. Создание ссылки доступно только владельцу файла и требует file:write; скачивание работает по секретному UUID без сессии.

## Управление файлами и ссылками

- DELETE `/api/file/delete_file/{file_id}` — удаляет запись `user_files` и физический файл из `storage/uploads`; связанные ссылки удаляются каскадно.
- DELETE `/api/file/delete_link/{link_id}` — удаляет одну ссылку владельца файла.
- DELETE `/api/file/delete_links/{file_id}` — удаляет все ссылки указанного файла владельца.
- GET `/api/file/get_links?file_id=1&link_type=one_time` — список ссылок владельца с фильтром по `file_id` и типу.
- POST `/api/file/create_expiring_link/{file_id}?expires_in_minutes=60&one_time=false` — создаёт ссылку с ограниченным сроком; после `expires_at` скачивание возвращает 410.

Допустимые значения `link_type`: `permanent` (постоянные без срока), `one_time` (активные одноразовые), `expired_one_time`/`used_one_time` (использованные одноразовые), `expired` (ссылки с истёкшим сроком), `timed` (активные срочные), `all`. Возвращается `{"links": [...]}` с `url`, `expires_at`, `download_count` и `status`.

## Экспорт участников группы

- GET `/api/group/export/{group_id}` — скачивает JSON-файл `group_{group_id}_users.json` с объектом `{ "users": [...] }`.

Каждый элемент содержит только `user_id`, `user_first_name`, `user_last_name`, `user_login`, `user_email`. Доступ защищён `group:read`; неизвестная группа возвращает 404.

## Автомобили (cars)

- POST `/api/car/create_car` — создание машины;
- GET `/api/car/get_cars` — список всех машин;
- GET `/api/car/get_car/{car_id}` — машина по ID;
- PUT `/api/car/update_car/{car_id}` — обновление;
- DELETE `/api/car/delete_car/{car_id}` — удаление.

Поля: car_brand, car_model, car_year, car_color, car_price, car_mileage, car_description, car_is_available. Права: car:read для всех авторизованных ролей, car:write/update/delete для Administrator и Moderator.

## Группы пользователей

- GET `/api/group/get_groups` — только id, название, описание всех групп;
- GET `/api/group/get_group/{group_id}` — данные группы и массив user_ids участников;
- POST `/api/group/create_group` — создание;
- PUT `/api/group/update_group/{group_id}` — изменение информации;
- PUT `/api/group/update_group_members/{group_id}` — полная замена массива участников;
- DELETE `/api/group/delete_group/{group_id}` — удаление группы и связей.

Связи хранятся в `group_users` с составным PK и FK. Read доступен всем авторизованным ролям, изменения — Administrator и Moderator через group:write/update/members/delete.

## Отклики на вакансии

- `POST /api/vacancy/apply/{vacancy_id}` — отклик текущего пользователя; используется permission `vacancy:apply`.
- `GET /api/vacancy/my_applications` — свои отклики; также нужен `vacancy:apply`.

Создающий вакансию пользователь сохраняется в `vacancies.created_by_user_id`. Отклики хранятся в `vacancy_applications` с FK на вакансию и пользователя и уникальной парой (вакансия, пользователь). Владелец получает уведомление на `users.user_email` через `email.message.EmailMessage` и `smtplib`.

SMTP задаётся только переменными окружения: `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_USE_SSL`, `SMTP_STARTTLS`. Если SMTP не настроен, отклик сохраняется, а API возвращает `email_status=not_configured`; пароль SMTP не хранится в проекте.

## Вакансии

- GET `/api/vacancy/get_vacancies?topic=it&page=1&limit=10` — список с фильтром по точной теме и пагинацией. По умолчанию архив скрыт; `include_archived=true` включает архив.
- GET `/api/vacancy/get_vacancy_by_id/{vacancy_id}` — получить одну вакансию.
- POST `/api/vacancy/create_vacancy` — создать (`vacancy:write`).
- PUT `/api/vacancy/update_vacancy/{vacancy_id}` — обновить (`vacancy:update`).
- POST `/api/vacancy/archive_vacancy/{vacancy_id}` — перенести в архив (`vacancy:archive`, мягкое удаление).
- DELETE `/api/vacancy/delete_vacancy/{vacancy_id}` — физически удалить (`vacancy:delete`).

Read доступен всем авторизованным ролям; Administrator и Moderator имеют запись/обновление/архивацию/удаление. Темы передаются строкой, например `it`, `бухгалтерия`, `производство`.

## Проверка доступа

Сначала выполните POST `/api/user/login`. Браузер сохранит cookie session_id.

| Действия | Доступ |
|---|---|
| Чтение пользователей (get_users, get_user_by_id) | разрешение user:read |
| Создание пользователя | разрешение user:write |
| PUT/PATCH обновление пользователя | разрешение user:update |
| Удаление пользователя | разрешение user:delete |
| Чтение меню/ролей/товаров | menu:read, role:read, product:read |
| Создание, обновление, удаление пунктов меню | menu:write, menu:update, menu:delete (Administrator) |
| Создание, обновление, удаление ролей; назначение роли | role:write, role:update, role:delete (Administrator) |
| Создание, обновление, удаление товаров | product:write, product:update, product:delete (Administrator или Moderator) |
| Операции корзины | cart:read/write/update/delete — только своя корзина по сессии, есть у всех ролей |

Все разделы работают через пермишены из domain/roles/permissions.py, привязанные к ролям таблицей role_permission: Administrator — все 20, Moderator — чтение всех разделов и управление товарами и своей корзиной, User — чтение и своя корзина. Изменение прав выполняется строками в role_permission без изменения кода.

Без действующей сессии — 401. Без нужной роли — 403 «У вас нет доступа к этому ресурсу».

В учебном дампе: Administrator=1, User=2, Moderator=3. При восстановлении другой базы проверьте соответствие id enum реальным ролям. Имена/удаление ролей через API требуют администратора; изменение встроенных ролей требует также согласованного изменения enum.

GET `/api/product/get_products?name=Кофе` фильтрует название по вхождению без учёта регистра. GET `/api/user/get_users?limit=10&page=1` использует пагинацию.

PUT `/api/cart/update_cart_item/{product_id}` принимает `{"count": 3}`. Идентификатор товара берётся из пути, пользователь — из сессии. Количество строго положительное. Повторное добавление товара атомарно увеличивает количество.

Ответы пользователей содержат user_id, имя, фамилию, логин и email; пароль и хеш не возвращаются. Пароль передаётся только при входе/создании/обновлении.

## Тесты

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

Нужен доступ MySQL CREATE/DROP DATABASE. Проверки создают БД `ptaktika_test_<случайный суффикс>`, копируют туда схему и данные, запускают отдельный сервер и удаляют тестовую БД после проверки. Рабочая база не изменяется. Обезличенный тестовый лог исключён из Git.

Виртуальное окружение, Python-кэш, логи и локальные секреты исключены из индекса Git; установленные локальные файлы остаются на диске.
