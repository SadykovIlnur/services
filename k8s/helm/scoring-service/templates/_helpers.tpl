{{/* Полное имя деплоймента/сервиса: scoring-service-sadykov-ii */}}
{{- define "scoring-service.fullname" -}}
{{- if .Values.fullnameOverride -}}
{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" -}}
{{- else -}}
{{- printf "%s-%s" .Values.app .Values.student | trunc 63 | trimSuffix "-" -}}
{{- end -}}
{{- end -}}

{{/* Имя ConfigMap: scoring-service-config-sadykov-ii */}}
{{- define "scoring-service.configMapName" -}}
{{- printf "%s-config-%s" .Values.app .Values.student | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{/* Общие labels */}}
{{- define "scoring-service.labels" -}}
student: {{ .Values.student }}
app: {{ .Values.app }}
{{- end -}}

{{/* Селекторные labels */}}
{{- define "scoring-service.selectorLabels" -}}
app: {{ .Values.app }}
instance: {{ .Values.student }}
{{- end -}}
