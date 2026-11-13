{{/* Полное имя деплоймента/сервиса: flow-selection-service-sadykov-ii */}}
{{- define "flow-selection-service.fullname" -}}
{{- if .Values.fullnameOverride -}}
{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" -}}
{{- else -}}
{{- printf "%s-%s" .Values.app .Values.student | trunc 63 | trimSuffix "-" -}}
{{- end -}}
{{- end -}}

{{/* Имя ConfigMap: flow-selection-service-config-sadykov-ii */}}
{{- define "flow-selection-service.configMapName" -}}
{{- printf "%s-config-%s" .Values.app .Values.student | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{/* Имя Secret: redis-credentials-sadykov-ii */}}
{{- define "flow-selection-service.secretName" -}}
{{- printf "redis-credentials-%s" .Values.student | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{/* Общие labels */}}
{{- define "flow-selection-service.labels" -}}
student: {{ .Values.student }}
app: {{ .Values.app }}
{{- end -}}

{{/* Селекторные labels */}}
{{- define "flow-selection-service.selectorLabels" -}}
app: {{ .Values.app }}
instance: {{ .Values.student }}
{{- end -}}
