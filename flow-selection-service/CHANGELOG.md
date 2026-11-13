# История изменений

## 9. SHIFT-5212
### Изменено
- config.py

## 8. SHIFT-5127
### Добавлено
- Dockerfile

## 7. SHIFT-5066.2
### Добавлено
- Кэш-хранилище Redis
- Тесты для клиента Redis
### Изменено
- Эндпоинт /api/products

## 6. SHIFT-4944
### Добавлено
- config/, dependencies.py, lifespan, клиент data-service (для связи сервиса с локальным хранилищем data-service)
- Тесты для клиента data-service
### Изменено
- Эндпоинт /api/products (определение типа клиента через data-service)
- Паттерн loan_id
- Тесты

## 5. SHIFT-4825
### Добавлено
- Файлы conctants: собственная линейка продуктов для repeater-клиента
### Изменено
- Эндпоинт /api/products, тесты: для repeater-клиента возвращается собственная линейка продуктов (взамен пустого списка)

## 4. SHIFT-4635
### Добавлено
- Файлы .gitlab-ci.yml, Dockerfile
### Изменено
- Интеграционные тесты написаны с использованием TestClient (было AsyncClient)
### Удалено
- Файл setup.cfg

## 3. SHIFT-4530
### Добавлено
- Тесты к существующему эндпоинту и схемам

## 2. SHIFT-4529
### Добавлено
- Эндпоинт /api/products (файл products.py)
- Файлы phone.py, product.py (директория schemas)
- Файл service.py
- Файл constants.py
- Описание проекта в README.md
- Файл примеров готовых запросов к сервису requests.http
### Изменено
- Файлы setup.cfg, pyproject.toml, CONTRIBUTING.md

## 1. Initial commit
### Добавлено
- Дерево(каркас) приложения
- Файлы .gitignore, .dockerignore, README.md, CHANGELOG.md, CONTRIBUTING.md, pyproject.toml, setup.cfg
