{{/* Полное имя деплоймента/сервиса: data-service-sadykov-ii */}}
{{- define "data-service.fullname" -}}
{{- if .Values.fullnameOverride -}}
{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" -}}
{{- else -}}
{{- printf "%s-%s" .Values.app .Values.student | trunc 63 | trimSuffix "-" -}}
{{- end -}}
{{- end -}}

{{/* Имя ConfigMap: data-service-config-sadykov-ii */}}
{{- define "data-service.configMapName" -}}
{{- printf "%s-config-%s" .Values.app .Values.student | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{/* Имя Secret: db-credentials-sadykov-ii */}}
{{- define "data-service.secretName" -}}
{{- printf "db-credentials-%s" .Values.student | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{/* Общие labels */}}
{{- define "data-service.labels" -}}
student: {{ .Values.student }}
app: {{ .Values.app }}
{{- end -}}

{{/* Селекторные labels (иммутабельные для Deployment/Service) */}}
{{- define "data-service.selectorLabels" -}}
app: {{ .Values.app }}
instance: {{ .Values.student }}
{{- end -}}
