# FLOW SELECTION SERVICE


## Описание проекта

API-сервис, который определяет тип клиента по номеру телефона (выполняя HTTP-запрос к `data-service`) и предоставляет ему список доступных кредитных продуктов.
В зависимости от типа клиента, сервис возвращает собственную линейку продуктов.
Типы клиентов:
- pioneer клиент — новый клиент.
- repeater клиент — повторный клиент (клиент имеющийся в хранилище data-service).
Список кредитных продуктов хранится к кэше Redis. Если соответствующий список отсутствует в кэше, выполняется HTTP-запрос к `data-service` на получение данного списка с его последующим сохранением в кэш. 


## Принцип работы сервиса:
При POST-запросе /api/products сервис:
- производит внутренний вызов в data-service (GET /user-data?phone=7XXXXXXXXXX);
- при получении кода:
  - 200 - клиент считается REPEATER (имеется в базе);
  - 404 - клиент считается PIONEER (отсутствует в базе);
- проверяет наличие соответствующей линейки продуктов в кэше Redis:
  - при наличии - возвращает его;
  - при отсутствии:
    - производит внутренний вызов в data-service (GET /api/products?flow_type={flow_type});
    - сохраняет полученный список в кэш;
    - возвращает полученный список.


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

2. Пример POST-запроса: получение списка кредитных продуктов повторным клиентом.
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
  "available_products": [
    {
      "name": "LoyaltyLoan",
      "max_amount": 50000,
      "term_days": 60,
      "interest_rate_daily": "1.8"
    },
    {
      "name": "AdvantagePlus",
      "max_amount": 120000,
      "term_days": 90,
      "interest_rate_daily": "1.6"
    },
    {
      "name": "PrimeCredit",
      "max_amount": 240000,
      "term_days": 120,
      "interest_rate_daily": "1.4"
    }
  ]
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

Примеры готовых запросов к сервису можно найти в файле ```requests.http```. (Требуется плагин "REST Client for Visual Studio Code".)


## Используемые технологии

- Python
- FastAPI
- Pydantic
- Redis
- Poetry
- Uvicorn
- Docker
- pytest


## Автор

[Sadykov Ilnur (GitHub)](https://github.com/SadykovIlnur)\
[Sadykov Ilnur (GitLab)](https://gitlab.shiftproject.tech/shift-python-dev/2026-1/homeworks/sadykov-ii)
