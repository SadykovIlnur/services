# FLOW SELECTION SERVICE


## Описание проекта

API-сервис, который определяет тип клиента по номеру телефона и предоставляет ему список доступных кредитных продуктов.
В зависимости от типа клиента, сервис возвращает:
- для нового (pioneer) клиента — список из нескольких кредитных продуктов.
- для повторного (repeater) клиента — пустой список.
В системе есть несколько заранее заданных кредитных продуктов.


## Документация для API:

После запуска проекта по адресу (http://127.0.0.1:8000/flow-selection/docs) и (http://127.0.0.1:8000/flow-selection/redoc) будет доступна документация для API. В документации описано, как работает API: приведены примеры запросов и ожидаемых ответов, коды ошибок.


## Доступные эндпоинты API:

- flow-selection/health (GET): проверка работоспособности приложения (Ответ: {"status": "ok"}).
- api/products (POST): передача номера телефона, получение списка кредитных продуктов.


## Запуск проекта

См. в файле CONTRIBUTING.md.


## Примеры запросов

1. Пример POST-запроса: получение списка кредитных продуктов новым клиентом.
POST .../api/products
```bash
{
  "phone": "79123456789"
}
```
Пример ответа:
```bash
{
  "flow_type": "pioneer",
  "available_products": [
    {
      "name": "MicroLoan",
      "max_amount": 3000000,
      "term_days": 30,
      "interest_rate_daily": "2.0"
    },
    {
      "name": "QuickMoney",
      "max_amount": 1500000,
      "term_days": 15,
      "interest_rate_daily": "2.5"
    },
    {
      "name": "ConsumerLoan",
      "max_amount": 50000000,
      "term_days": 90,
      "interest_rate_daily": "1.5"
    }
  ]
}
```

2. Пример POST-запроса: повторное получение списка кредитных продуктов.
POST .../api/products
```bash
{
  "phone": "79123456789"
}
```
Пример ответа:
```bash
{
  "flow_type": "repeater",
  "available_products": []
}
```

3. Пример POST-запроса: получение списка кредитных продуктов невалидным номером телефона.
POST .../api/products
```bash
{
  "phone": "99123456789"
}
```
Пример ответа:
```bash
{
  "detail": 
  [
    {
      "type": "string_pattern_mismatch",
      "loc": [
        "body",
        "phone"
      ],
      "msg": "String should match pattern '^7\\d{10}$'",
      "input": "99123456789",
      "ctx": {
        "pattern": "^7\\d{10}$"
      }
    }
  ]
}
```

Примеры готовых запросов к сервису можно найти в файле ```requests.http```.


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
