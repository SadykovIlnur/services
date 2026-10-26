## Запуск проекта

1. Клонировать репозиторий:
```bash
git clone git@gitlab.shiftproject.tech:2222/shift-python-dev/2026-1/homeworks/sadykov-ii/services.git
``` 
 
2. Установить зависимости:
```bash 
task install-data
``` 

3. Запустить проект: 
```bash 
task run-data
```

- Для выполнения консольных команд требуется установленный раннер Task.
- Запуск pytest в data-service:
```bash 
task test-data
``` 
- Запуск mypy в data-service:
```bash 
task mypy-data
``` 
- Запуск ruff check в data-service:
```bash 
task lint-data
```
- Проверить форматирование в data-service:
 ```bash 
task format-data
```
