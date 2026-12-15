from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter(prefix="/product-form", tags=["product-form"])


LOGIN_HTML = """
<section id="login-section">
  <h2>Вход</h2>
  <form id="login-form">
    <label>Логин<input name="login" autocomplete="username" required maxlength="255"></label>
    <label>Пароль<input name="password" type="password" autocomplete="current-password" required maxlength="255"></label>
    <button type="submit">Войти</button>
  </form>
</section>
<section id="form-section" hidden>
  <p>Вход выполнен. Доступ к операции проверяется сервером по разрешению.</p>
  <button id="logout" type="button">Выйти</button>
</section>
<p id="result" role="status" aria-live="polite"></p>
"""

STYLE = """
<style>
  body { font-family: Arial, sans-serif; max-width: 680px; margin: 36px auto; padding: 0 16px; color: #202124; }
  h1 { font-size: 1.55rem; }
  form { display: grid; gap: 12px; }
  label { display: grid; gap: 5px; }
  input, select { box-sizing: border-box; padding: 8px; font: inherit; max-width: 100%; }
  button { width: fit-content; padding: 8px 14px; font: inherit; cursor: pointer; }
  .row { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
  #result { margin-top: 18px; white-space: pre-wrap; }
</style>
"""

SCRIPT = """
<script>
const loginSection = document.getElementById('login-section');
const formSection = document.getElementById('form-section');
const result = document.getElementById('result');
function message(text) { result.textContent = text; }
function setLoggedIn(value) { loginSection.hidden = value; formSection.hidden = !value; }
function showError(data, status) { return data.detail || `Ошибка HTTP ${status}`; }

 document.getElementById('login-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  try {
    const response = await fetch('/api/user/login', {
      method: 'POST', headers: {'Content-Type':'application/json'}, credentials:'same-origin',
      body: JSON.stringify({login:form.get('login'), password:form.get('password')})
    });
    const data = await response.json();
    if (!response.ok) throw new Error(showError(data, response.status));
    event.currentTarget.reset(); setLoggedIn(true); message('Вход выполнен.');
  } catch (error) { message(`Не удалось войти: ${error.message}`); }
});

document.getElementById('logout').addEventListener('click', async () => {
  try { await fetch('/api/user/logout', {method:'POST', credentials:'same-origin'}); }
  finally { setLoggedIn(false); message('Вы вышли из системы.'); }
});
</script>
"""


CREATE_HTML = """<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Создать товар</title>""" + STYLE + """</head><body>
<h1>Создание товара в каталоге</h1>
""" + LOGIN_HTML + """
<form id="product-form">
  <label>Название<input name="product_name" required maxlength="255"></label>
  <label>Описание<input name="product_description" maxlength="255"></label>
  <div class="row">
    <label>Категория<input name="product_category" maxlength="100"></label>
    <label>Цена<input name="product_price" type="number" min="0" max="99999999.99" step="0.01" required></label>
  </div>
  <div class="row">
    <label>Количество на складе<input name="product_stock" type="number" min="0" step="1" value="0" required></label>
    <label>Доступен
      <select name="product_is_available"><option value="true" selected>Да</option><option value="false">Нет</option></select>
    </label>
  </div>
  <button type="submit">Создать товар</button>
</form>
<script>
document.getElementById('product-form').addEventListener('submit', async (event) => {
  event.preventDefault(); const form = new FormData(event.currentTarget);
  const product = {
    product_name: form.get('product_name'),
    product_description: form.get('product_description') || null,
    product_category: form.get('product_category') || null,
    product_price: Number(form.get('product_price')),
    product_stock: Number(form.get('product_stock')),
    product_is_available: form.get('product_is_available') === 'true'
  };
  try {
    const response = await fetch('/api/product/create_product', {
      method:'POST', headers:{'Content-Type':'application/json'}, credentials:'same-origin', body:JSON.stringify(product)
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || `Ошибка HTTP ${response.status}`);
    event.currentTarget.reset();
    message(`Товар создан: ID ${data.product_id}, ${data.product_name}, цена ${data.product_price}`);
  } catch (error) { message(`Не удалось создать товар: ${error.message}`); }
});
</script>
""" + SCRIPT + """</body></html>"""


UPDATE_HTML = """<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Обновить товар</title>""" + STYLE + """</head><body>
<h1>Обновление товара в каталоге</h1>
""" + LOGIN_HTML + """
<form id="load-form">
  <label>ID товара<input name="product_id" type="number" min="1" step="1" required></label>
  <button type="submit">Загрузить товар</button>
</form>
<hr>
<form id="product-form">
  <label>Название<input name="product_name" required maxlength="255"></label>
  <label>Описание<input name="product_description" maxlength="255"></label>
  <div class="row">
    <label>Категория<input name="product_category" maxlength="100"></label>
    <label>Цена<input name="product_price" type="number" min="0" max="99999999.99" step="0.01" required></label>
  </div>
  <div class="row">
    <label>Количество на складе<input name="product_stock" type="number" min="0" step="1" required></label>
    <label>Доступен
      <select name="product_is_available"><option value="true">Да</option><option value="false">Нет</option></select>
    </label>
  </div>
  <button type="submit">Сохранить изменения</button>
</form>
<script>
let productId = null;
const productForm = document.getElementById('product-form');
const setFormEnabled = (enabled) => { for (const control of productForm.elements) control.disabled = !enabled; };
setFormEnabled(false);

document.getElementById('load-form').addEventListener('submit', async (event) => {
  event.preventDefault(); const id = Number(new FormData(event.currentTarget).get('product_id'));
  try {
    const response = await fetch('/api/product/get_products', {credentials:'same-origin'});
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || `Ошибка HTTP ${response.status}`);
    const product = data.products.find(item => item.product_id === id);
    if (!product) throw new Error('Товар с таким ID не найден');
    productId = id;
    for (const field of ['product_name','product_description','product_category','product_price','product_stock']) {
      productForm.elements[field].value = product[field] ?? '';
    }
    productForm.elements.product_is_available.value = String(Boolean(product.product_is_available));
    setFormEnabled(true); message(`Загружен товар ${product.product_name} (ID ${id}).`);
  } catch (error) { productId = null; setFormEnabled(false); message(`Не удалось загрузить товар: ${error.message}`); }
});

productForm.addEventListener('submit', async (event) => {
  event.preventDefault(); if (!productId) return;
  const form = new FormData(productForm);
  const product = {
    product_name: form.get('product_name'),
    product_description: form.get('product_description') || null,
    product_category: form.get('product_category') || null,
    product_price: Number(form.get('product_price')),
    product_stock: Number(form.get('product_stock')),
    product_is_available: form.get('product_is_available') === 'true'
  };
  try {
    const response = await fetch(`/api/product/update_product/${productId}`, {
      method:'PUT', headers:{'Content-Type':'application/json'}, credentials:'same-origin', body:JSON.stringify(product)
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || `Ошибка HTTP ${response.status}`);
    message(`Товар обновлён: ID ${data.product_id}, ${data.product_name}, цена ${data.product_price}`);
  } catch (error) { message(`Не удалось обновить товар: ${error.message}`); }
});
</script>
""" + SCRIPT + """</body></html>"""


@router.get("/create", response_class=HTMLResponse, summary="Форма создания товара")
def create_product_form():
    return HTMLResponse(CREATE_HTML)


@router.get("/update", response_class=HTMLResponse, summary="Форма обновления товара")
def update_product_form():
    return HTMLResponse(UPDATE_HTML)
