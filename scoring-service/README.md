# SCORING SERVICE


## Описание проекта

API-сервис, который на основе данных клиента (возраст, доход, тип занятости, наличие недвижимости, кредитной истории, которая хранится в data-service) и списка кредитных продуктов производит скоринг, возвращает решение по сумме набранных баллов и, при одобрении, один продукт.
В запросе сервис принмает список products (список кредитных продуктов) и объект user_data (данные клиента).
Возвращает сервис лучший продукт из переданных, на который хватает баллов; если ни один продукт не подходит по баллам, выдается отказ.
Перед выполнением скоринга сервис выполняет антифродовую проверку в antifraud-service.
После успешного одобрения профиль нового клиента сохраняется в базе данных сервиса data-service, а если это повторный клиент, добавляется запись в кредитную историю. (В рамках проекта для формирования истории займов пользователя считаем, что пользователь всегда берет максимально доступные суммы из тех, что пришли в ответе products.)


## Правила оценки заявки на кредит

1. Начисление баллов (общие правила):
- Возраст:
  - 18-25 лет: +1 балл
  - 26-40 лет: +3 балла
  - Старше 40 лет: +2 балла
- Доход:
  - 10 000 - 29 999: +1 балл
  - 30 000 - 49 999: +2 балла
  - 50 000 и выше: +3 балла
- Тип занятости:
  - Фриланс: +1 балл
  - Полная занятость: +3 балла
- Наличие недвижимости:
  - Имеется: +2 балла

2. Начисление баллов (дополнительные правила для повторных клиентов):
- Возраст первого кредита:
  - Старше 1 года: +3 балла
- Сумма последнего кредита:
  - 49 999 и ниже: +1 балл
  - 50 000 - 100 000: +2 балла
  - 100 001 и выше: +3 балла

3. Соответствие суммы баллов продуктам:
- Для нового клиента:
  - 0-4 балла: Отказ (ничего не одобрено)
  - 5-6 баллов: MicroLoan
  - 7-8 баллов: QuickMoney
  - 9 баллов и выше: ConsumerLoan
- Для повторного клиента:
  - 0–5 баллов: Отказ (ничего не одобрено)
  - 6–7 баллов: LoyaltyLoan
  - 8–9 баллов: AdvantagePlus
  - 10 баллов и выше: PrimeCredit


## Принцип работы сервиса:

При POST-запросе /api/scoring/pioneer сервис:
- производит внутренний вызов в antifraud-service для проведения антифродовой проверки (POST /api/antifraud/pioneer/check);
  - при получении решения "rejected" от antifraud-service сервис возвращает решение "rejected" с product: null;
- производит скоринг клиента;
- при получении решения "accepted": формирует запись клиента: профиль (из данных запроса) и первую запись в кредитную историю;
- публикует событие pioneer_accepted в Kafka с данными в data-service.

При POST-запросе /api/scoring/repeater сервис:
- производит внутренний вызов в antifraud-service для проведения антифродовой проверки (POST /api/antifraud/repeater/check);
  - при получении решения "rejected" от antifraud-service сервис возвращает решение "rejected" с product: null;
- производит внутренний вызов в data-service на получение данных клиента (GET /user-data?phone=7XXXXXXXXXX);
- при получении кода:
  - 200 - получает профиль и историю для скоринга (клиент имеется в базе);
  - 404 - возвращает ошибку 404 (клиент отсутствует в базе);
- производит скоринг клиента;
- при получении решения "accepted": формирует новую запись в кредитную историю;
- публикует событие repeater_accepted в Kafka с данными в data-service.

Взаимодействие между сервисами scoring-service и data-service осуществляется:
- запросы на создание/обновление/добавление данных через брокер сообщений Kafka;
- GET-запросы по HTTP.
Взаимодействие между сервисами antifraud-service и data-service осуществляется:
- GET-запросы по HTTP.


## Публикуемые события в Kafka:

После одобрения заявки (`decision = "accepted"`) сервис публикует в топик `scoring_results` одно из событий:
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


## Документация для API:

После запуска проекта по адресу (http://127.0.0.1:8020/scoring/docs) и (http://127.0.0.1:8020/scoring/redoc) будет доступна документация для API. В документации описано, как работает API: приведены примеры запросов и ожидаемых ответов, коды ошибок.


## Доступные эндпоинты API:

- scoring/health (GET): проверка работоспособности приложения (Ответ: {"status": "ok"}).
- api/scoring/pioneer (POST): передача данных клиента и списка кредитных продуктов; получение решения скоринга (accepted/rejected) и одного из переданных продуктов/null.
- api/scoring/repeater (POST): передача телефонного номера клиента и списка кредитных продуктов; получение решения скоринга (accepted/rejected) и одного из переданных продуктов/null.


## Запуск проекта

См. в файле CONTRIBUTING.md.


## Примеры запросов

1. Пример POST-запроса: Успешный запрос (Решение: accepted) (Кол-во набранных баллов: 10).
POST .../api/scoring/pioneer
```bash
{
  "user_data": {
    "phone": "79123456789",
    "age": 28,
    "monthly_income": 45000,
    "employment_type": "full_time",
    "has_property": true
  },
  "products": [
    {"name": "MicroLoan", "max_amount": 30000, "term_days": 30, "interest_rate_daily": 2.0},
    {"name": "QuickMoney", "max_amount": 1500000, "term_days": 15, "interest_rate_daily": 2.5}
  ]
}
```
Пример ответа:
```bash
{
  "decision": "accepted",
  "product": {
    "name": "QuickMoney",
    "max_amount": 1500000,
    "term_days": 15,
    "interest_rate_daily": "2.5"
  }
}
```

2. Пример POST-запроса: Успешный запрос (Решение: rejected) (Кол-во набранных баллов: 4).
POST .../api/scoring/pioneer
```bash
{
  "user_data": {
    "phone": "79123456789",
    "age": 25,
    "monthly_income": 30000,
    "employment_type": "freelance",
    "has_property": false
  },
  "products": [
    {"name": "MicroLoan", "max_amount": 30000, "term_days": 30, "interest_rate_daily": 2.0},
    {"name": "QuickMoney", "max_amount": 1500000, "term_days": 15, "interest_rate_daily": 2.5},
    {"name": "ConsumerLoan", "max_amount": 50000000, "term_days": 90, "interest_rate_daily": 1.5}
  ]
}
```
Пример ответа:
```bash
{
  "decision": "rejected",
  "product": null
}
```

3. Пример POST-запроса: Невалидные данные в запросе (отсутствует возраст в запросе).
POST .../api/scoring/pioneer
```bash
{
  "user_data": {
    "phone": "79123456789",
    "monthly_income": 10000,
    "employment_type": "full_time",
    "has_property": true
  },
  "products": [
    {"name": "MicroLoan", "max_amount": 30000, "term_days": 30, "interest_rate_daily": 2.0},
    {"name": "QuickMoney", "max_amount": 1500000, "term_days": 15, "interest_rate_daily": 2.5},
    {"name": "ConsumerLoan", "max_amount": 50000000, "term_days": 90, "interest_rate_daily": 1.5}
  ]
}
```
Пример ответа:
```bash
{
  "detail": [
    {
      "type": "missing",
      "loc": [
        "body",
        "user_data",
        "age"
      ],
      "msg": "Field required",
      "input": {
        "phone": "79123456789",
        "monthly_income": 10000,
        "employment_type": "full_time",
        "has_property": true
      }
    }
  ]
}
```

4. Пример POST-запроса: Успешный запрос (Решение: accepted) (Кол-во набранных баллов: 17).
POST .../api/scoring/repeater
```bash
{
  "user_data": {
    "phone": "79111111111",
    "age": 30,
    "monthly_income": 80000,
    "employment_type": "full_time",
    "has_property": true
  },
  "products": [
    {"name": "LoyaltyLoan", "max_amount": 50000, "term_days": 60, "interest_rate_daily": 1.8},
    {"name": "AdvantagePlus", "max_amount": 120000, "term_days": 90, "interest_rate_daily": 1.6},
    {"name": "PrimeCredit", "max_amount": 200000, "term_days": 120, "interest_rate_daily": 1.4}
  ]
}
```
Пример ответа:
```bash
{
  "decision": "accepted",
  "product": {
    "name": "PrimeCredit",
    "max_amount": 200000,
    "term_days": 120,
    "interest_rate_daily": "1.4"
  }
}
```

5. Пример POST-запроса: Успешный запрос (Решение: rejected) (Кол-во набранных баллов: 5).
POST .../api/scoring/repeater
```bash
{
  "user_data": {
    "phone": "79111111916",
    "age": 20,
    "monthly_income": 15000,
    "employment_type": "freelance",
    "has_property": false
  },
  "products": [
    {"name": "LoyaltyLoan", "max_amount": 50000, "term_days": 60, "interest_rate_daily": 1.8},
    {"name": "AdvantagePlus", "max_amount": 120000, "term_days": 90, "interest_rate_daily": 1.6},
    {"name": "PrimeCredit", "max_amount": 200000, "term_days": 120, "interest_rate_daily": 1.4}
  ]
}
```
Пример ответа:
```bash
{
  "decision": "rejected",
  "product": null
}
```

6. Пример POST-запроса: Ошибка 404 (клиент с данным номером телефона отсутствует в базе).
POST .../api/scoring/repeater
```bash
{
  "user_data": {
    "phone": "79999999999",
    "age": 20,
    "monthly_income": 15000,
    "employment_type": "freelance",
    "has_property": false
  },
  "products": [
    {"name": "LoyaltyLoan", "max_amount": 50000, "term_days": 60, "interest_rate_daily": 1.8},
    {"name": "AdvantagePlus", "max_amount": 120000, "term_days": 90, "interest_rate_daily": 1.6},
    {"name": "PrimeCredit", "max_amount": 200000, "term_days": 120, "interest_rate_daily": 1.4}
  ]
}
```
Пример ответа:
```bash
{
  "detail": "Такого клиента не существует."
}
```

Примеры готовых запросов к сервису можно найти в файлах ```requests_*.http```.  (Требуется плагин "REST Client for Visual Studio Code".)


## Используемые технологии

- Python
- FastAPI
- Pydantic
- Kafka
- Poetry
- Uvicorn
- Docker
- pytest


## Автор

[Sadykov Ilnur (GitHub)](https://github.com/SadykovIlnur)\
[Sadykov Ilnur (GitLab)](https://gitlab.shiftproject.tech/shift-python-dev/2026-1/homeworks/sadykov-ii)
