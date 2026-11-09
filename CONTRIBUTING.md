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

3. Создать и заполнить файл data-service/.env

4. Запустить Docker Desktop

5. Поднять инфраструктуру:
```bash 
docker compose up -d
``` 

6. Запустить сервисы в трех разных терминалах: 
```bash 
task run-data-migration:
```
```bash 
task run-scoring
```
```bash 
task run-flow
```

- Для выполнения консольных команд требуется установленный раннер Task.
- Сервисы flow-selection-service и scoring-service требует наличие запущенного сервиса data-service. 
- Применение миграций происходят автоматически при старте приложения.
- Остановка контейнеров:
```bash 
docker compose stop
```
