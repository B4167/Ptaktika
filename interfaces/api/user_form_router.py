from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter(prefix="/user-form", tags=["user-form"])

html = """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Создать пользователя</title>
    <style>
        body { font-family: Arial, sans-serif; max-width: 560px; margin: 40px auto; padding: 0 16px; }
        h1 { font-size: 1.5rem; }
        form { display: grid; gap: 12px; }
        label { display: grid; gap: 5px; }
        input { padding: 8px; font: inherit; }
        button { width: fit-content; padding: 8px 14px; font: inherit; cursor: pointer; }
        #result { white-space: pre-wrap; }
        #logout { margin: 12px 0; }
    </style>
</head>
<body>
    <h1>Создание пользователя</h1>
    <section id="login-section">
        <h2>Вход администратора</h2>
        <form id="login-form">
            <label>Логин<input name="login" autocomplete="username" required maxlength="255"></label>
            <label>Пароль<input name="password" type="password" autocomplete="current-password" required maxlength="255"></label>
            <button type="submit">Войти</button>
        </form>
    </section>
    <section id="create-section" hidden>
        <button id="logout" type="button">Выйти</button>
        <form id="create-form">
            <label>Имя<input name="first_name" required maxlength="255"></label>
            <label>Фамилия<input name="last_name" required maxlength="255"></label>
            <label>Логин<input name="login" required maxlength="255" autocomplete="off"></label>
            <label>Email<input name="email" type="email" required maxlength="255"></label>
            <label>Пароль<input name="password" type="password" required maxlength="255" autocomplete="new-password"></label>
            <button type="submit">Создать пользователя</button>
        </form>
    </section>
    <p id="result" role="status" aria-live="polite"></p>
    <script>
        const loginSection = document.getElementById('login-section');
        const createSection = document.getElementById('create-section');
        const result = document.getElementById('result');

        function showResult(message) { result.textContent = message; }
        function setAuthenticated(value) {
            loginSection.hidden = value;
            createSection.hidden = !value;
        }

        document.getElementById('login-form').addEventListener('submit', async (event) => {
            event.preventDefault();
            const form = new FormData(event.currentTarget);
            try {
                const response = await fetch('/api/user/login', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    credentials: 'same-origin',
                    body: JSON.stringify({login: form.get('login'), password: form.get('password')})
                });
                const data = await response.json();
                if (!response.ok) throw new Error(data.detail || `Ошибка ${response.status}`);
                event.currentTarget.reset();
                setAuthenticated(true);
                showResult('Вход выполнен. Создание пользователя доступно при наличии user:write.');
            } catch (error) {
                showResult(`Не удалось войти: ${error.message}`);
            }
        });

        document.getElementById('create-form').addEventListener('submit', async (event) => {
            event.preventDefault();
            const form = new FormData(event.currentTarget);
            const user = Object.fromEntries(form.entries());
            try {
                const response = await fetch('/api/user/create_user', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    credentials: 'same-origin',
                    body: JSON.stringify(user)
                });
                const data = await response.json();
                if (!response.ok) {
                    if (response.status === 401) setAuthenticated(false);
                    throw new Error(data.detail || `Ошибка ${response.status}`);
                }
                event.currentTarget.reset();
                showResult(`Пользователь создан:\nID: ${data.user_id}\nИмя: ${data.first_name} ${data.last_name}\nЛогин: ${data.login}\nEmail: ${data.email}`);
            } catch (error) {
                showResult(`Не удалось создать пользователя: ${error.message}`);
            }
        });

        document.getElementById('logout').addEventListener('click', async () => {
            await fetch('/api/user/logout', {method: 'POST', credentials: 'same-origin'});
            setAuthenticated(false);
            showResult('Вы вышли из системы.');
        });
    </script>
</body>
</html>
"""


@router.get("/", response_class=HTMLResponse, summary="Форма создания пользователя")
def user_form():
    return HTMLResponse(html)
