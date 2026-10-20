## Запуск проекта

1. Клонировать репозиторий 
```bash
git clone git@shift.gitlab.yandexcloud.net:shift-python/y2026/homeworks/sadykov-ii/services.git
``` 
 
2. Перейти в директорию app/:
```bash 
cd services/flow-selection-service/src/app/
``` 
 
3. Установить зависимости
```bash 
poetry install
``` 

4. Запустить проект: 
```bash 
poetry run uvicorn service:app --reload
```
