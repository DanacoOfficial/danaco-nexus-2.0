{{/* Nazwa zasobu usługi: nexus-<klucz> (updateServer → nexus-update-server). */}}
{{- define "nexus.name" -}}
{{- printf "nexus-%s" (. | kebabcase) -}}
{{- end -}}

{{- define "nexus.labels" -}}
app.kubernetes.io/part-of: nexus-platform
app.kubernetes.io/managed-by: {{ .root.Release.Service }}
helm.sh/chart: {{ printf "%s-%s" .root.Chart.Name .root.Chart.Version }}
{{ include "nexus.selector" . }}
{{- end -}}

{{- define "nexus.selector" -}}
app.kubernetes.io/name: {{ include "nexus.name" .key }}
app.kubernetes.io/instance: {{ .root.Release.Name }}
{{- end -}}

{{- define "nexus.image" -}}
{{- $tag := default .root.Chart.AppVersion .root.Values.global.imageTag -}}
{{- printf "%s/%s:%s" .root.Values.global.imageRegistry .service.image $tag -}}
{{- end -}}

{{- define "nexus.publicUrl" -}}
{{- printf "https://%s.%s" .host .root.Values.global.baseDomain -}}
{{- end -}}
