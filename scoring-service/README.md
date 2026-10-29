# SCORING SERVICE


## Описание проекта

API-сервис, который на основе данных клиента (возраст, доход, тип занятости, наличие недвижимости, кредитной истории, которая хранится в data-service) и списка кредитных продуктов производит скоринг, возвращает решение по сумме набранных баллов и, при одобрении, один продукт.
В запросе сервис принмает список products (список кредитных продуктов) и либо телефонный номер клиента, либо объект user_data (данные клиента), если это новый клиент.
Возвращает сервис лучший продукт из переданных, на который хватает баллов; если ни один продукт не подходит по баллам, выдается отказ.
После успешного одобрения профиль клиента сохраняется в локальном хранилище сервиса data-service, а если это повторный клиент, добавляется запись в кредитную историю. (В рамках проекта для формирования истории займов пользователя считаем, что пользователь всегда берет максимально доступные суммы из тех, что пришли в ответе products.)


## Правила оценки заявки на кредит

1. Немедленные отказы:
- Для нового клиента:
  - Возраст менее 18 лет.
  - Ежемесячный доход менее 10000.
  - Статус занятости: безработный.
- Для повторного клиента:
  - Возраст менее 18 лет.
  - Наличие открытого кредита с датой выдачи более 180 дней.
  - «Просрочка» (на любом из займов в истории).

2. Начисление баллов (общие правила):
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

3. Начисление баллов (дополнительные правила для повторных клиентов):
- Возраст первого кредита:
  - Старше 1 года: +3 балла
- Сумма последнего кредита:
  - 49 999 и ниже: +1 балл
  - 50 000 - 100 000: +2 балла
  - 100 001 и выше: +3 балла

4. Соответствие суммы баллов продуктам:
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
- производит скоринг клиента;
- при получении решения "accepted": формирует запись клиента: профиль (из данных запроса) и первую запись в кредитную историю;
- производит put-запрос с данными в data-service.

При POST-запросе /api/scoring/repeater сервис:
- производит внутренний вызов в data-service на получение данных клиента (GET /user-data?phone=7XXXXXXXXXX);
- при получении кода:
  - 200 - получает профиль и историю для скоринга (клиент имеется в базе);
  - 404 - возвращает ошибку 404 (клиент отсутствует в базе);
- производит скоринг клиента;
- при получении решения "accepted": формирует новую запись в кредитную историю;
- производит put-запрос с данными в data-service.


## Документация для API:

После запуска проекта по адресу (http://127.0.0.1:8020/scoring/docs) и (http://127.0.0.1:8020/scoring/redoc) будет доступна документация для API. В документации описано, как работает API: приведены примеры запросов и ожидаемых ответов, коды ошибок.


## Доступные эндпоинты API:

- scoring/health (GET): проверка работоспособности приложения (Ответ: {"status": "ok"}).
- api/scoring/pioneer (POST): передача данных клиента и списка кредитных продуктов; получение решения скоринга (accepted/rejected) и одного из переданных продуктов/null.
- api/scoring/repeater (POST): передача телефонного номера клиента и списка кредитных продуктов; получение решения скоринга (accepted/rejected) и одного из переданных продуктов/null.


## Запуск проекта

См. в файле CONTRIBUTING.md.
Сервис scoring-service требует наличие запущенного сервиса data-service. 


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
  "phone": "79111111111",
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
POST .../api/scoring/pioneer
```bash
{
  "phone": "79111111116",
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
POST .../api/scoring/pioneer
```bash
{
  "phone": "79999999999",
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

Примеры готовых запросов к сервису можно найти в файлах ```requests_*.http```.  (Требуется плагин "REST Client for Visual Studio Code")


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
