## Запуск проекта

1. Клонировать репозиторий:
```bash
git clone git@gitlab.shiftproject.tech:2222/shift-python-dev/2026-1/homeworks/sadykov-ii/services.git
``` 
 
2. Установить зависимости:
```bash 
task install-scoring
``` 

3. Запустить проект: 
```bash 
task run-scoring
```

- Для выполнения консольных команд требуется установленный раннер Task.
- Запуск pytest в scoring-service:
```bash 
task test-scoring
``` 
- Запуск mypy в scoring-service:
```bash 
task mypy-scoring
``` 
- Запуск ruff check в scoring-service:
```bash 
task lint-scoring
```
- Проверить форматирование в scoring-service:
 ```bash 
task format-scoring
```
