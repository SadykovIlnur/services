## Запуск проекта

1. Клонировать репозиторий:
```bash
git clone git@gitlab.shiftproject.tech:2222/shift-python-dev/2026-1/homeworks/sadykov-ii/services.git
``` 
 
2. Установить зависимости:
```bash 
task install-flow
``` 

3. Запустить проект: 
```bash 
task run-flow
```

- Для выполнения консольных команд требуется установленный раннер Task.
- Запуск pytest в flow-selection-service:
```bash 
task test-flow
``` 
- Запуск mypy в flow-selection-service:
```bash 
task mypy-flow
``` 
- Запуск ruff check в flow-selection-service:
```bash 
task lint-flow
```
- Проверить форматирование в flow-selection-service:
 ```bash 
task format-flow
```
