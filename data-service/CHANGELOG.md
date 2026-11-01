# История изменений

## 3. SHIFT-5002
### Добавлено
- Клиент Kafka Consumer
### Изменено
- Тесты

## 2. SHIFT-4944
### Изменено
- Паттерн loan_id на формат `loan_{phone}_{timestamp}`

## 1. SHIFT-4943
### Добавлено
- Дерево(каркас) приложения
- Файлы .gitignore, .dockerignore, README.md, CHANGELOG.md, CONTRIBUTING.md, pyproject.toml, requests.http (файл примеров готовых запросов к сервису), Dockerfile
- Эндпоинт /user-data (директория api)
- Pydantic-схемы (директория schemas)
- Отдельный класс in-memory хранилища данных
- Тесты
- Тестовые данные, заполняемые при старте приложения
