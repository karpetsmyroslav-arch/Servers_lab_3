# Лабораторна робота №3

RESTful API для обліку витрат на Flask із базою даних PostgreSQL. Робота з БД іде через ORM (SQLAlchemy), схема версіонується міграціями (Alembic), вхідні дані перевіряються схемами marshmallow. Дані зберігаються між перезапусками.

> *Адептус Адміністратум більше не тримає облік у пам'яті сервітора. Кожен трон тепер записано в PostgreSQL, і жоден не витрачено понад баланс.*

## Варіант індивідуального завдання

Номер залікової книжки: **N = 5**.

```
V = (N % 3) + 1 = (5 % 3) + 1 = 2 + 1 = 3
```

**Варіант 3 - рахунки користувача (Account).** Окрема сутність `Account (id, user_id, balance)`, ендпоінт поповнення рахунку, а при створенні витрати її сума автоматично списується з балансу рахунку.

Як це реалізовано:

- У кожного користувача рівно один рахунок (`UNIQUE (user_id)`). Він створюється з нульовим балансом в одній транзакції з користувачем, тому користувача без рахунку не буває. Міграція `0002` створює рахунки й для користувачів, що існували до неї.
- `POST /user/<user_id>/account/deposit` поповнює рахунок, `GET /user/<user_id>/account` показує баланс.
- `POST /record` перевіряє баланс, списує суму й створює запис в одній транзакції: або відбувається і списання, і запис, або нічого. Якщо коштів не вистачає, сервіс повертає `400` з `"error": "insufficient_funds"`, а баланс не змінюється. Витратити весь баланс до нуля можна.
- Рядок рахунку блокується на час транзакції (`SELECT ... FOR UPDATE`), тому паралельні витрати не можуть разом піти в мінус. Це перевіряє тест `test_concurrent_spending_never_overdraws`. Додатково в БД стоїть обмеження `CHECK (balance >= 0)`.
- Видалення запису гроші на рахунок **не повертає**: завдання описує лише списання при створенні витрати. Разом з користувачем видаляються його рахунок і записи.
- Баланс зберігається як `NUMERIC(14, 2)` і не може перевищити `999999999999.99`. Поповнення понад цю межу дає `400` з `"error": "balance_limit_exceeded"`.

## Запуск через Docker Compose

Потрібні [Git](https://git-scm.com/) та [Docker](https://docs.docker.com/get-docker/) із Compose v2 (входить до Docker Desktop).

```bash
git clone <URL репозиторію>
cd <тека репозиторію>
docker compose up --build --detach --wait
```

Застосунок буде доступний на `http://localhost:8080`. Зупинити його: `docker compose down`. Дані лежать у томі `pgdata` і переживають `down`/`up`. Видалити їх разом з томом: `docker compose down -v`.

Compose запускає два контейнери:

| Сервіс | Що робить |
| --- | --- |
| `db` | PostgreSQL 18. Порт відкрито лише на `127.0.0.1` для локальної розробки й тестів |
| `app` | Застосунок. Стартує лише після того, як `db` пройде перевірку `pg_isready`. Перед запуском gunicorn [`docker-entrypoint.sh`](docker-entrypoint.sh) застосовує всі нові міграції (`flask db upgrade`) |

### Змінні середовища

Усі мають значення за замовчуванням, тож `.env` не обов'язковий. Щоб їх змінити, скопіюйте [`.env.example`](.env.example) у `.env`.

| Змінна | За замовчуванням | Призначення |
| --- | --- | --- |
| `APP_PORT` | `8080` | Порт застосунку на хості |
| `DB_PORT` | `5432` | Порт PostgreSQL на хості |
| `POSTGRES_USER` | `expense` | Користувач БД |
| `POSTGRES_PASSWORD` | `expense` | Пароль БД. Для чогось, крім локального запуску, задайте власний |
| `POSTGRES_DB` | `expense` | Назва БД |
| `POSTGRES_HOST`, `POSTGRES_PORT` | `localhost`, `5432` | Адреса БД для застосунку. У Compose встановлюються автоматично (`db:5432`) |

## API

| Ендпоінт | Призначення | Успіх | Помилки |
| --- | --- | --- | --- |
| `GET /users` | Список користувачів | `200` | |
| `GET /user/<user_id>` | Один користувач | `200` | `404` |
| `POST /user` | Створити користувача (і його рахунок) | `201` | `400` |
| `DELETE /user/<user_id>` | Видалити користувача, його рахунок і записи | `204` | `404` |
| `GET /user/<user_id>/account` | Рахунок користувача | `200` | `404` |
| `POST /user/<user_id>/account/deposit` | Поповнити рахунок | `200` | `400`, `404` |
| `GET /category` | Список категорій | `200` | |
| `POST /category` | Створити категорію | `201` | `400` |
| `DELETE /category/<category_id>` | Видалити категорію та її записи | `204` | `404` |
| `GET /record?user_id=X&category_id=Y` | Записи за фільтром | `200` | `400` |
| `GET /record/<record_id>` | Один запис | `200` | `404` |
| `POST /record` | Створити запис і списати суму з рахунку | `201` | `400` |
| `DELETE /record/<record_id>` | Видалити запис | `204` | `404` |
| `GET /healthz/live` | Процес живий | `200` | |
| `GET /healthz/ready` | Застосунок має з'єднання з БД | `200` | `503` |

### Тіла запитів

`POST /user` і `POST /category` приймають непорожнє ім'я до 100 символів:

```json
{ "name": "Anna" }
```

`POST /user/<user_id>/account/deposit`:

```json
{ "amount": 100.50 }
```

Відповідь - рахунок після поповнення:

```json
{ "id": 1, "user_id": 1, "balance": "100.50" }
```

`POST /record`:

```json
{ "user_id": 1, "category_id": 1, "amount": 30.25 }
```

Відповідь - запис і залишок на рахунку після списання:

```json
{
  "id": 1,
  "user_id": 1,
  "category_id": 1,
  "created_at": "2026-01-01T12:00:00.000000+00:00",
  "amount": "30.25",
  "remaining_balance": "70.25"
}
```

- `id` та `created_at` (UTC, ISO-8601) встановлює сервер.
- `amount` - від 0.01 до 1000000000, не більше двох знаків після коми, без округлення (`1.999` - помилка). Приймається числом або рядком. Суми й баланс повертаються рядком, щоб клієнт не втратив точність на `float`; у БД вони зберігаються як `NUMERIC`.
- Користувач і категорія мають існувати, інакше `400`.

### Помилки

Усі помилки мають поля `error` та `message`. Якщо дані не пройшли перевірку схемою, додається поле `errors` з переліком проблем для кожного поля:

```json
{
  "error": "invalid_request",
  "message": "Request validation failed",
  "errors": {
    "user_id": ["Not a valid integer."],
    "category_id": ["Missing data for required field."],
    "amount": ["Must be between 0.01 and 1000000000."]
  }
}
```

Помилки, що не стосуються окремого поля, лежать під ключем `_schema`. Так, для `GET /record` без параметрів:

```json
{
  "error": "invalid_request",
  "message": "Request validation failed",
  "errors": {
    "_schema": ["At least one query parameter ('user_id' or 'category_id') is required for filtration"]
  }
}
```

Недостатньо коштів:

```json
{
  "error": "insufficient_funds",
  "message": "Insufficient account balance: 69.50 available, 80.00 required"
}
```

Невідомі поля в тілі запиту відхиляються з `400`. Невідомі query-параметри ігноруються. Ідентифікатор у шляху, що не вміщується в `INTEGER` (наприклад, `/user/99999999999`), дає `404`.

### Фільтрація записів

Для `GET /record` потрібен хоча б один параметр: `user_id` або `category_id`. Якщо передано обидва, запис має відповідати обом. Якщо нічого не знайдено, повертається `200` і порожній масив. Значення, що не є додатним цілим числом (наприклад, `user_id=abc`), дає `400`.

## Структура

| Файл | Вміст |
| --- | --- |
| [`app/models.py`](app/models.py) | Моделі ORM `User`, `Category`, `Account`, `Record` зі зв'язками та обмеженнями |
| [`app/schemas.py`](app/schemas.py) | Схеми marshmallow: вхідні (перетворюють JSON на DTO) та вихідні |
| [`app/accounts.py`](app/accounts.py) | Рахунки: перегляд, поповнення, списання |
| [`app/users.py`](app/users.py), [`app/categories.py`](app/categories.py), [`app/records.py`](app/records.py) | Маршрути |
| [`app/validation.py`](app/validation.py) | Завантаження тіла запиту та query-параметрів через схему |
| [`app/errors.py`](app/errors.py) | Єдиний JSON-формат помилок |
| [`app/config.py`](app/config.py) | Підключення до БД зі змінних середовища |
| [`migrations/versions/`](migrations/versions) | Міграції схеми |

### Схема БД

```
users (id, name)
  ├── accounts (id, user_id UNIQUE → users.id ON DELETE CASCADE, balance >= 0)
  └── records  (id, user_id → users.id ON DELETE CASCADE,
                category_id → categories.id ON DELETE CASCADE,
                created_at, amount > 0)
categories (id, name)
```

### Валідація

Кожен вхідний JSON і query-рядок проходить через схему з [`app/schemas.py`](app/schemas.py). Після перевірки схема повертає незмінний DTO (`NewName`, `NewRecord`, `Deposit`, `RecordFilter`), і далі по застосунку передаються лише ці DTO, а не сирий JSON. Відповіді серіалізуються вихідними схемами (`UserSchema`, `AccountSchema`, `RecordSchema` тощо). Останній рубіж - обмеження в самій БД: `NOT NULL`, зовнішні ключі, `CHECK (amount > 0)`, `CHECK (balance >= 0)`.

## Міграції

| Версія | Що робить |
| --- | --- |
| [`0001`](migrations/versions/0001_initial_schema.py) | Таблиці `users`, `categories`, `records` - схема з лабораторної №2 |
| [`0002`](migrations/versions/0002_accounts.py) | Таблиця `accounts` (варіант 3) і рахунки для наявних користувачів |

У Docker міграції застосовуються автоматично при старті контейнера. Локально:

```bash
flask db upgrade                       # застосувати всі міграції
flask db downgrade base                # відкотити всі
flask db migrate -m "опис змін"        # згенерувати нову міграцію після зміни моделей
flask db check                         # перевірити, що моделі й міграції збігаються
```

## Колекція Bruno

> Священні запити записані в YAML, щоб жоден хмарний єретик не міг їх відібрати.

Колекція лежить у [`bruno_collection/`](bruno_collection) у форматі OpenCollection (YAML), потрібен [Bruno](https://www.usebruno.com/) версії 3 або новішої.

1. У Bruno виберіть **Open Collection** і вкажіть теку `bruno_collection`.
2. Виберіть середовище. Адресу застосунку задає змінна `base_url`:
   - `local` - `http://localhost:8080`;
   - `remote` - адреса-заглушка, замініть її на адресу свого сервера.
3. Запускайте запити згори вниз або всю папку через **Run**. Запити `Setup ...` і `Create ...` самі зберігають id для наступних.

Папка **Accounts** перевіряє варіант 3: новий рахунок порожній, поповнення, некоректна сума, поповнення неіснуючого користувача, списання витрати, відмова при нестачі коштів, витрата всього балансу і видалення рахунку разом з користувачем. Папка **Records** спершу поповнює рахунок, щоб було з чого списувати.

Кожна папка створює потрібні їй дані та видаляє їх за собою. Запити містять тести статус-кодів і вмісту відповідей.

Запуск із терміналу (потрібен Node.js):

```bash
cd bruno_collection
npx @usebruno/cli run --env local
npx @usebruno/cli run --env local --env-var base_url=http://localhost:8081   # інша адреса
```

## Локальна розробка

Потрібен Python 3.13 і запущений контейнер з БД:

```bash
docker compose up --detach --wait db

python -m venv .venv
source .venv/bin/activate      # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt -r requirements-dev.txt
# на Windows: pip install -r requirements.txt -r requirements-dev.txt -r requirements-windows.txt

flask db upgrade               # створити схему
flask run --port 8080          # запуск на http://localhost:8080
ruff check .                   # лінтер
ruff format --check .          # перевірка форматування
pytest                         # тести
```

Тести працюють з окремою БД `expense_test` (створюється автоматично), тож дані розробки не чіпають. Схему тестової БД будують ті самі міграції: на початку тестів вони проганяються вгору, вниз до нуля і знову вгору, а окремий тест перевіряє, що вони збігаються з моделями.

## CI

Workflow [`.github/workflows/ci.yml`](.github/workflows/ci.yml) при кожному `push` або `pull_request` у `main` чи `master` запускає лінтер, піднімає PostgreSQL і проганяє тести, перевіряє відповідність міграцій моделям, збирає Docker-образ, піднімає весь стек і проганяє проти нього колекцію Bruno.
