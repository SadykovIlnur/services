# SCORING SERVICE


## Описание проекта

API-сервис, который на основе данных клиента (возраст, доход, тип занятости, наличие недвижимости) и списка кредитных продуктов производит скоринг, возвращает решение по сумме набранных баллов и, при одобрении, один продукт.
В запросе сервис принмает объект user_data (данные клиента) и список products (список кредитных продуктов).
Возвращает сервис лучший продукт из переданных, на который хватает баллов; если ни один продукт не подходит по баллам, выдается отказ.
После успешного одобрения профиль клиента сохраняется в локальном хранилище сервиса.


## Правила оценки заявки на кредит

1. Немедленные отказы:
- Возраст менее 18 лет.
- Ежемесячный доход менее 10000.
- Статус занятости: безработный.

2. Начисление баллов:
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

3. Соответствие суммы баллов продуктам:
- 0-4 балла: Отказ (ничего не одобрено)
- 5-6 баллов: MicroLoan
- 7-8 баллов: QuickMoney
- 9 баллов и выше: ConsumerLoan


## Документация для API:

После запуска проекта по адресу (http://127.0.0.1:8000/scoring/docs) и (http://127.0.0.1:8000/scoring/redoc) будет доступна документация для API. В документации описано, как работает API: приведены примеры запросов и ожидаемых ответов, коды ошибок.


## Доступные эндпоинты API:

- scoring/health (GET): проверка работоспособности приложения (Ответ: {"status": "ok"}).
- api/scoring/pioneer (POST): передача данных клиента и списка кредитных продуктов; получение решения скоринга (accepted/rejected) и одного из переданных продуктов/null.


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
