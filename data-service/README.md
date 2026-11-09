# DATA SERVICE


## Описание проекта

API-сервис данных, который хранит список кредитных продуктов, а также все данные о клиентах(профиль и кредитную историю) в базе данных, предоставляя API-интерфейс для управления этой информацией. Сервис поддерживает создание, обновление и получение данных пользователей, получение информации о кредитных продуктах, интегрирован с другими сервисами системы.


## Обрабатываемые события из Kafka:

При старте приложения поднимается фоновый consumer, который читает топик `scoring_results`, который содержит события, публикуемые scoring-service:
- `pioneer_accepted` — новый клиент; событие содержит `profile` и первую `history_entry`;
- `repeater_accepted` — повторный клиент; событие содержит только `history_entry` (профиль не меняется).
Ключ сообщения — номер телефона клиента (`phone`).
Все события версионированы (текущая версия — "version": 1)

Примеры сообщений Kafka:
1. pioneer_accepted
```json
{
  "version": 1,
  "occurred_at": "2024-01-15T12:30:45.123Z",
  "phone": "79123456789",
  "event": "pioneer_accepted",
  "profile": {
    "age": 25,
    "monthly_income": 35000,
    "employment_type": "full_time",
    "has_property": false
  },
  "history_entry": {
    "loan_id": "loan_79123456789_20240115123045",
    "product_name": "StarterLoan",
    "amount": 30000,
    "issue_date": "2024-01-15",
    "term_days": 90,
    "status": "open",
    "close_date": null
  }
}
```

2. repeater_accepted
```json
{
  "version": 1,
  "occurred_at": "2024-06-20T15:22:10.456Z",
  "phone": "79123456789",
  "event": "repeater_accepted",
  "profile": null,
  "history_entry": {
    "loan_id": "loan_79123456789_20240620152210",
    "product_name": "LoyaltyLoan",
    "amount": 50000,
    "issue_date": "2024-06-20",
    "term_days": 60,
    "status": "open",
    "close_date": null
  }
}
```


## Данные, необходимые для работы с проектом:

- Переменные окружения; указываются в файле ```.env```, расположенном в корне проекта. Пример заполнения указан в файле .env.example.
```bash
DB_USER — имя пользователя БД.
DB_PASSWORD — пароль пользователя БД.
DB_NAME — имя БД.
DB_HOST — адрес, по которому приложение будет соединяться с базой данных. При работе в сети Docker network вместо адреса указывают имя контейнера, где запущен сервер БД.
DB_PORT — порт, по которому сервис будет обращаться к базе данных. 5432 — это порт по умолчанию для PostgreSQL.
DB_ECHO - необходимость логирования SQL-запросов (True/False).
```


## Документация для API:

После запуска проекта по адресу (http://127.0.0.1:8010/data-service/docs) и (http://127.0.0.1:8010/data-service/redoc) будет доступна документация для API. В документации описано, как работает API: приведены примеры запросов и ожидаемых ответов, коды ошибок.


## Доступные эндпоинты API:

- /data-service/health (GET): проверка работоспособности приложения (Ответ: {"status": "ok"}).
- /user-data?phone={phone} (GET): получение данных о пользователе: профиль и список истории займов.
- /user-data (PUT): создание/обновление данных о пользователе. А именно: создание/обновление профиля, добавление новой записи в историю, обновление статуса существующего займа. комбинированное обновление.
- /api/products (api/products?flow_type={flow_type}) (GET): получение списка кредитных продуктов (с возможностью фильтрации по типу флоу: pioneer / repeater).


## Запуск проекта

См. в файле services/CONTRIBUTING.md.


## Начальные данные:

После запуска проекта автоматически создаются тестовые клиенты с разными профилями и кредитной историей. При необходимости их можно откорректировать или дополнить в файлах data/*.csv.
При запуске приложения автоматически:
1. заполняется таблица loan_status из CSV-файла loan_status.csv со значениями: «open», «closed».
2. заполняется таблица employment_type из CSV-файла employment_type.csv со значениями: «freelance», «full_time».
3. заполняется таблица product из CSV-файла product.csv с кредитными продуктами:
- MicroLoan
- QuickMoney
- ConsumerLoan
- LoyaltyLoan
- AdvantagePlus
- PrimeCredit
4. заполняется таблица profile CSV-файла profile.csv профилями клиентов.
5. заполняется таблица loan из CSV-файла loan.csv тестовыми займами.


## Примеры запросов

1. Пример GET-запроса: Получение полных данных пользователя: профиль и список истории займов.
GET .../user-data?phone=79123456789
Пример ответа:
```bash
{
  "phone": "79123456789",
  "profile": {
    "age": 30,
    "monthly_income": 50000,
    "employment_type": "full_time",
    "has_property": true
  },
  "history": [
    {
      "loan_id": "loan_79123456789_20250115120000",
      "product_name": "LoyaltyLoan",
      "amount": 50000,
      "issue_date": "2025-01-15",
      "term_days": 90,
      "status": "open",
      "close_date": null
    },
    {
      "loan_id": "loan_79123456789_20230601120000",
      "product_name": "PrimeCredit",
      "amount": 120000,
      "issue_date": "2023-06-01",
      "term_days": 180,
      "status": "closed",
      "close_date": "2023-11-28"
    }
  ]
}
```

2. Пример PUT-запроса: Создание/обновление профиля.
PUT .../user-data
```bash
{
  "phone": "79123456789",
  "profile": {
    "age": 30,
    "monthly_income": 50000,
    "employment_type": "full_time",
    "has_property": true
  }
}
```
Пример ответа:
```bash
HTTP/1.1 201 Created
```

3. Пример PUT-запроса: Добавление новой записи в историю. (Запись считается новой, если в запросе присутствует поле новым `loan_id` клиента.)
PUT .../user-data
```bash
{
  "phone": "79123456789",
  "loan_entry": {
    "loan_id": "loan_79123456789_20250620120000",
    "product_name": "AdvantagePlus",
    "amount": 100000,
    "issue_date": "2025-06-20",
    "term_days": 120,
    "status": "open",
    "close_date": null
  }
}
```
Пример ответа:
```bash
HTTP/1.1 200 OK
```

4. Пример PUT-запроса: Обновление статуса существующего займа. (Поля доступные для обновления :`status`, `close_date`. Остальные поля записи не меняются.)
PUT .../user-data
```bash
{
  "phone": "79123456789",
  "loan_entry": {
    "loan_id": "loan_79123456789_20250620120000",
    "status": "closed",
    "close_date": "2025-04-15"
  }
}
```
Пример ответа:
```bash
HTTP/1.1 200 OK
```

5. Пример PUT-запроса: Комбинированное обновление (одновременное обновление профиля и добавление/обновление записи истории).
PUT .../user-data
```bash
{
  "phone": "79123456789",
  "profile": {
    "age": 31,
    "monthly_income": 55000,
    "employment_type": "full_time",
    "has_property": true
  },
  "loan_entry": {
    "loan_id": "loan_79123456789_20250915120000",
    "product_name": "PrimeCredit",
    "amount": 150000,
    "issue_date": "2025-09-15",
    "term_days": 180,
    "status": "open",
    "close_date": null
  }
}
```
Пример ответа:
```bash
HTTP/1.1" 201 Created
```

Примеры готовых запросов к сервису можно найти в файле ```requests.http```.  (Требуется плагин "REST Client for Visual Studio Code")


## Используемые технологии

- Python
- FastAPI
- Pydantic
- PostgreSQL
- SQLAlchemy
- Alembic
- Kafka
- Poetry
- Uvicorn
- Docker
- pytest


## Автор

[Sadykov Ilnur (GitHub)](https://github.com/SadykovIlnur)\
[Sadykov Ilnur (GitLab)](https://gitlab.shiftproject.tech/shift-python-dev/2026-1/homeworks/sadykov-ii)
