# ANTIFRAUD SERVICE


## Описание проекта

API-сервис, который на основе данных клиента (возраст, доход, тип занятости, наличие недвижимости, кредитной истории, которая хранится в data-service) производит проверку клиентов на предмет мошеннических операций, возвращает решение по результатам антифрод-проверки и причины провала проверки.


## Правила антифрод-проверки

1. Общие проверки:
- Возраст не менее 18 лет.
- Ежемесячный доход не менее 10000.
- Статус занятости: любой кроме "безработный".

2. Дополнительные проверки для PIONEER-клиента:
- Лимит заявок за 24 часа не превышает: 3 шт. по одному номеру телефона.
- Отсутствие недвижимости при низком доходе (менее 30_000 ден.ед.).

3. Дополнительные проверки для REPEATER-клиента:
- Отсутствие просроченных платежей в кредитной истории.
- Отсутствие резкого изменения данных профиля (Производится сравнение с профилем из последнего (по дате) кредита. Проверка применяется, если разница между датой заявки и датой последнего кредита менее 30 дней.): 
  - Рост дохода более +100% (текущий доход ≥ 2 × прошлый доход). 
  - Падение дохода более 50% (текущий доход ≤ 0.5 × прошлый доход). 
  - Изменение статуса занятости с "full_time" на "freelance" или "unemployed".


## Принцип работы сервиса:

При POST-запросе /api/antifraud/pioneer/check сервис:
- регистрирует заявку в Redis и получает количество выполненных заявок по данному номеру телефона за последние 24 часа;
- производит антифрод-проверку pioneer-клиента;
- возвращает решение со списком причин отказа.

При POST-запросе /api/antifraud/repeater/check сервис:
- производит внутренний вызов в data-service на получение данных клиента (GET /user-data?phone=7XXXXXXXXXX);
- при получении кода:
  - 200 - получает профиль и историю для антифрод-проверки (клиент имеется в базе);
  - 404 - возвращает ошибку 502 (клиент отсутствует в базе);
- производит антифрод-проверку repeater-клиента;
- возвращает решение со списком причин отказа.

Взаимодействие между сервисами antifraud-service и data-service осуществляется:
- GET-запросы по HTTP.


## Документация для API:

После запуска проекта по адресу (http://127.0.0.1:8030/antifrauding/docs) и (http://127.0.0.1:8030/antifrauding/redoc) будет доступна документация для API. В документации описано, как работает API: приведены примеры запросов и ожидаемых ответов, коды ошибок.


## Доступные эндпоинты API:

- antifrauding/health (GET): проверка работоспособности приложения (Ответ: {"status": "ok"}).
- /api/antifraud/pioneer/check (POST): передача данных клиента; получение решения антифродовой проверки (passed/rejected) для pioneer-клиента.
- /api/antifraud/repeater/check (POST): передача данных клиента; получение решения антифродовой проверки (passed/rejected) для repeater-клиента.


## Запуск проекта

См. в файле CONTRIBUTING.md.


## Примеры запросов

1. Пример POST-запроса: Успешный запрос (Решение: passed).
POST .../api/antifraud/pioneer/check
```bash
{
  "user_data": {
    "phone": "79123456789",
    "age": 28,
    "monthly_income": 45000,
    "employment_type": "full_time",
    "has_property": true
  }
}
```
Пример ответа:
```bash
{
  "decision": "passed",
  "reasons": []
}
```

2. Пример POST-запроса: Успешный запрос (Решение: passed).
POST .../api/antifraud/repeater/check
```bash
{
  "phone": "79111111111",
  "current_profile": {
    "age": 35,
    "monthly_income": 80000,
    "employment_type": "full_time",
    "has_property": true
  }
}
```
Пример ответа:
```bash
{
  "decision": "passed",
  "reasons": []
}
```

3. Пример POST-запроса: Успешный запрос (Решение: rejected).
POST .../api/antifraud/repeater/check
```bash
{
  "phone": "79222222222",
  "current_profile": {
    "age": 17,
    "monthly_income": 9000,
    "employment_type": "unemployed",
    "has_property": true
  }
}
```
Пример ответа:
```bash
{
  "decision": "rejected",
  "reasons": [
    "B1: Age is below minimum threshold (min: 18 years).",
    "B2: Monthly income is below minimum threshold (min: 10,000 RUB).",
    "B3: Employment type is unemployed.",
    "R2.2: Significant income change detected (income decreased by 82%).",
    "R2.3: Significant employment type change detected (employment type changed to unemployed)."
  ]
}
```

4. Пример POST-запроса: Ошибка 502 (клиент с данным номером телефона отсутствует в базе).
POST .../api/antifraud/repeater/check
```bash
{
  "phone": "71111111111",
  "current_profile": {
    "age": 35,
    "monthly_income": 80000,
    "employment_type": "full_time",
    "has_property": true
  }
}
```
Пример ответа:
```bash
{
  "detail": "Клиент не найден в сервисе данных."
}
```

Примеры готовых запросов к сервису можно найти в файлах ```requests_*.http```.  (Требуется плагин "REST Client for Visual Studio Code")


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
