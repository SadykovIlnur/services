## I. Запуск проекта (локально в Docker-контейнерах)

1. Клонировать репозиторий 
```bash
git clone git@gitlab.shiftproject.tech:2222/shift-python-dev/2026-1/homeworks/sadykov-ii/services.git
``` 
 
2. Создать и заполнить файл .env

3. Запустить Docker Desktop

4. Поднять инфраструктуру:
```bash 
docker compose up --build -d
``` 


- Остановка контейнеров:
```bash 
docker compose stop
```
или
```bash 
docker compose down
```


## II. Запуск проекта (на удаленном сервере в Kubernetes кластере)

1. Перед началом работы убедитесь, что у вас есть:
- настроенный `kubectl` на удаленном сервере, который смотрит в нужный кластер;
- доступ к GitLab Container Registry;
- Docker для сборки образов;
- данные для подключения к PostgreSQL на удаленном сервере;
- данные для подключения к Redis на удаленном сервере;
- данные для подключения к Kafka на удаленном сервере;
- установленный Otel-collector на удаленном сервере;
- установленный Jaeger на удаленном сервере;
- установленный Prometheus на удаленном сервере;
- установленная Grafana на удаленном сервере.

2.  Клонируйте репозиторий:
```bash
git clone git@gitlab.shiftproject.tech:2222/shift-python-dev/2026-1/homeworks/sadykov-ii/services.git
```
 
3. Соберите и опубликуйте Docker-образы сервисов (data-service, flow-selection-service, scoring-service) в GitLab Container Registry.

4. Укажите ссылку на образы в deployment.yaml (k8s/) spec.template.spec.containers.image (включая тег).

5. Укажите нужные данные в configmap.yaml, secret.yaml (k8s/) сервисов, а также откорректируйте префиксы metadata и лейблы для ресурсов.


На удаленном сервере:

6. Создайте namespace 'test':
```bash
kubectl create namespace test
```

7. Создайте папку services:
```bash
mkdir services
```

8. Перейти в папку services:
```bash
cd services
```

9. Скопируйте папку k8s со всем содержимым на сервер любым удобным способом.

10. Создайте Secret для registry:
```bash
kubectl create secret docker-registry gitlab-regcred-sadykov \
  --docker-server=<точный адрес registry (с портом)> \
  --docker-username=<логин-или-deploy-token-username> \
  --docker-password=<пароль-или-токен> \
  --namespace=test
```

11. Применение манифестов:
```bash
kubectl apply -R -f k8s/ -n test
```


## Остановка и удаление созданных ресурсов (на удаленном сервере в Kubernetes кластере)

1. Остановка подов:
```bash
kubectl scale deployment data-service-sadykov-ii -n test --replicas=0
kubectl scale deployment flow-selection-service-sadykov-ii -n test --replicas=0
kubectl scale deployment scoring-service-sadykov-ii -n test --replicas=0
```

2. Удаление деплойментов:
```bash
kubectl delete deployment data-service-sadykov-ii -n test
kubectl delete deployment flow-selection-service-sadykov-ii -n test
kubectl delete deployment scoring-service-sadykov-ii -n test
```
или
```bash
kubectl delete deployment -n test -l 'student=sadykov-ii'
```

3. Удаление сервисов:
```bash
kubectl delete svc data-service-sadykov-ii -n test
kubectl delete svc flow-selection-service-sadykov-ii -n test
kubectl delete svc scoring-service-sadykov-ii -n test
```
или
```bash
kubectl delete svc -n test -l 'student=sadykov-ii'
```

4. Удаление ConfigMap:
```bash
kubectl delete configmap data-service-config-sadykov-ii -n test
kubectl delete configmap flow-selection-service-config-sadykov-ii -n test
kubectl delete configmap scoring-service-config-sadykov-ii -n test
```
или
```bash
kubectl delete configmap -n test -l 'student=sadykov-ii'
```

5. Удаление Секретов:
```bash
kubectl delete secret db-credentials-sadykov-ii -n test
kubectl delete secret redis-credentials-sadykov-ii -n test
```

6. Удаление Секрета registry:
```bash
kubectl delete secret gitlab-regcred-sadykov -n test
```

7. Удаление манифестов:
```bash
rm -rf services/k8s/
```

8. Финальные проверки:
```bash
kubectl get po,svc,deploy,rs,cm,secret -n test | grep sadykov-ii
kubectl get po,svc,deploy,rs,cm,secret -n test -l 'student=sadykov-ii'
```


## III. Запуск проекта (на удаленном сервере в Kubernetes кластере с использованием пакетного менеджера Helm)

Запуск проекта с использованием пакетного менеджера Helm аналогичен стандартному запуску на удаленном сервере за исключением:

1. (Дополнительно) Перед началом работы убедитесь, что у вас есть:
- пакетный менеджер `helm` на удаленном сервере;

4. Укажите ссылку на образы в values.yaml (k8s/helm/) image (включая тег).

5. Укажите нужные данные в values.yaml (k8s/helm/) сервисов, а также откорректируйте префиксы metadata и лейблы для ресурсов.


На удаленном сервере:

9. Скопируйте папку k8s/helm/ со всем содержимым на сервер любым удобным способом.

11. Установка чартов:
```bash
helm upgrade --install data-service-sadykov-ii helm/data-service -n test
helm upgrade --install scoring-service-sadykov-ii helm/scoring-service -n test
helm upgrade --install flow-selection-service-sadykov-ii helm/flow-selection-service -n test
```


## Остановка и удаление созданных ресурсов (на удаленном сервере в Kubernetes кластере)

1. Удаление сервисов:
```bash
helm uninstall data-service-sadykov-ii -n test
helm uninstall scoring-service-sadykov-ii -n test
helm uninstall flow-selection-service-sadykov-ii -n test
```

2. Удаление Секрета registry:
```bash
kubectl delete secret gitlab-regcred-sadykov -n test
```

3. Удаление чартов:
```bash
rm -rf services/helm/
```

4. Финальные проверки:
```bash
kubectl get po,svc,deploy,rs,cm,secret -n test | grep sadykov-ii
kubectl get po,svc,deploy,rs,cm,secret -n test -l 'student=sadykov-ii'
helm list
```