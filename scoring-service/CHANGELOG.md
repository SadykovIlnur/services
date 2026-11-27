# История изменений

## 8. SHIFT-5382
### Добавлено
- Клиент antifraud-service, схемы antifraud-service (для связи scoring-service с antifraud-service)
### Изменено
- Логика сервиса(перед скорингом выполняется антифрод-проверка) (scoring/service.py)
- Схема RepeaterScoringRequest(принимает данные клиента)
- Тесты
- файлы README, request_*.http
### Удалено
- Проверки немедленного отказа (score_calculate.py) 

## 7. SHIFT-5212
### Изменено
- config.py

## 6. SHIFT-5127
### Добавлено
- Dockerfile

## 5. SHIFT-5002
### Добавлено
- Клиент Kafka Producer (для PUT-запросов)
### Изменено
- Тесты
### Удалено
- HTTP-записи PUT /user-data 

## 4. SHIFT-4944
### Добавлено
- config, dependencies.py, lifespan, клиент data-service, схемы data_service (для связи сервиса с локальным хранилищем data-service)
- Тесты для новго кода
### Изменено
- Эндпоинты api/scoring/pioneer, api/scoring/repeater (осуществляют запрос в data-service)
- Тесты

## 3. SHIFT-4943
### Изменено
- README.md (Правила скоринга для повторного клиента)
- score_calculate.py (Правила скоринга для повторного клиента)
- тесты

## 2. SHIFT-4825
### Добавлено
- Эндпоинт /api/scoring/repeater
- Pydantic-схемы (для нового эндпоинта) (RepeaterScoringRequest, CreditHistory)
- Отдельный класс in-memory хранилища данных
- Тестовые данные, заполняемые при старте приложения
- Тесты (для нового кода)
- requests_repeater.http (файл примеров готовых запросов к сервису для эндпоинта /api/scoring/repeater)
### Изменено
- README.md
- Зафиксировал правила скоринга в constants.py
- Вынес общие правила начисления баллов в отдельный файл scoring_rules.py.

## 1. SHIFT-4686
### Добавлено
- Дерево(каркас) приложения
- Файлы .gitignore, .dockerignore, README.md, CHANGELOG.md, CONTRIBUTING.md, pyproject.toml, requests.http (файл примеров готовых запросов к сервису), Dockerfile
- Эндпоинт /api/scoring/pioneer (директория api)
- Pydantic-схемы (директория schemas)
- Тесты
