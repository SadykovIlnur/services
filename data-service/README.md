# DATA SERVICE


## Описание проекта

API-сервис данных, который хранит все данные о клиентах(профиль и кредитную историю) в локальной памяти, предоставляя API-интерфейс для управления этой информацией. Сервис поддерживает создание, обновление и получение данных пользователей, готов к интеграции с другими сервисами системы.


## Документация для API:

После запуска проекта по адресу (http://127.0.0.1:8010/data-service/docs) и (http://127.0.0.1:8010/data-service/redoc) будет доступна документация для API. В документации описано, как работает API: приведены примеры запросов и ожидаемых ответов, коды ошибок.


## Доступные эндпоинты API:

- /data-service/health (GET): проверка работоспособности приложения (Ответ: {"status": "ok"}).
- /user-data?phone={phone} (GET): получение данных о пользователе: профиль и список истории займов.
- /user-data (PUT): создание/обновление данных о пользователе. А именно: создание/обновление профиля, добавление новой записи в историю, обновление статуса существующего займа. комбинированное обновление.


## Запуск проекта

См. в файле CONTRIBUTING.md.


## Начальные данные:

После запуска проекта автоматически создаются тестовые клиенты с разными профилями и кредитной историей. При необходимости их можно откорректировать или дополнить в файле initial_test_datas.py.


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
- Poetry
- Uvicorn
- pytest


## Автор

[Sadykov Ilnur (GitHub)](https://github.com/SadykovIlnur)\
[Sadykov Ilnur (GitLab)](https://shift.gitlab.yandexcloud.net/shift-python/y2026/homeworks/sadykov-ii)
