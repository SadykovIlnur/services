## Запуск проекта

1. Клонировать репозиторий 
```bash
git clone git@shiftproject.gitlab.yandexcloud.net:shift-python/y2026/homeworks/sadykov-ii/services.git
``` 
 
2. Установить зависимости
```bash 
task install-data
``` 
```bash
task install-scoring
``` 
```bash
task install-flow
``` 
 
3. Запустить Docker Desktop

4. Поднять инфраструктуру:
```bash 
docker compose up -d
``` 

5. Запустить сервисы в трех разных терминалах: 
```bash 
task run-data
```
```bash 
task run-scoring
```
```bash 
task run-flow
```

- Для выполнения консольных команд требуется установленный раннер Task.
- Сервисы flow-selection-service и scoring-service требует наличие запущенного сервиса data-service. 
