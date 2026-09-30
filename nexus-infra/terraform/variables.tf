variable "kubeconfig_path" {
  description = "Plik kubeconfig klastra docelowego."
  type        = string
}

variable "kube_context" {
  description = "Kontekst kubeconfig (pusty — bieżący)."
  type        = string
  default     = null
}

variable "namespace" {
  description = "Przestrzeń nazw usług Nexus."
  type        = string
  default     = "nexus"
}

variable "base_domain" {
  description = "Domena bazowa usług publicznych: account.<domena>, cloud.<domena>, assistant.<domena>, updates.<domena>."
  type        = string
}

variable "ingress_address" {
  description = "Publiczny adres IPv4 kontrolera ingress (cel rekordów DNS)."
  type        = string

  validation {
    condition     = can(cidrhost("${var.ingress_address}/32", 0))
    error_message = "ingress_address musi być adresem IPv4."
  }
}

variable "image_tag" {
  description = "Znacznik obrazów usług (wydanie); pusty — appVersion wykresu."
  type        = string
  default     = ""
}

variable "chart_path" {
  description = "Ścieżka wykresu Helm nexus-platform."
  type        = string
  default     = "../helm/nexus-platform"
}

variable "cluster_issuer" {
  description = "ClusterIssuer cert-managera wystawiający certyfikat TLS domen usług."
  type        = string
  default     = "letsencrypt"
}

variable "account_secrets" {
  description = "Sekrety Nexus Account: DATABASE_URL, REDIS_URL, NEXUS_DATA_ENCRYPTION_KEYS, SMTP_URL, MAIL_FROM, klucze OAuth i Stripe (B6, B9)."
  type        = map(string)
  sensitive   = true

  validation {
    condition     = alltrue([for key in ["DATABASE_URL", "REDIS_URL", "NEXUS_DATA_ENCRYPTION_KEYS", "SMTP_URL", "MAIL_FROM"] : contains(keys(var.account_secrets), key)])
    error_message = "account_secrets wymaga DATABASE_URL, REDIS_URL, NEXUS_DATA_ENCRYPTION_KEYS, SMTP_URL i MAIL_FROM."
  }
}

variable "cloud_secrets" {
  description = "Sekrety Nexus Cloud: DATABASE_URL, S3_ENDPOINT, S3_BUCKET, S3_ACCESS_KEY_ID, S3_SECRET_ACCESS_KEY (szyfrowanie SSE po stronie magazynu, ADR-0024)."
  type        = map(string)
  sensitive   = true

  validation {
    condition     = alltrue([for key in ["DATABASE_URL", "S3_ENDPOINT", "S3_BUCKET", "S3_ACCESS_KEY_ID", "S3_SECRET_ACCESS_KEY"] : contains(keys(var.cloud_secrets), key)])
    error_message = "cloud_secrets wymaga DATABASE_URL, S3_ENDPOINT, S3_BUCKET, S3_ACCESS_KEY_ID i S3_SECRET_ACCESS_KEY."
  }
}

variable "assistant_secrets" {
  description = "Sekrety asystenta: DATABASE_URL, NEXUS_DATA_ENCRYPTION_KEYS i opcjonalne klucze dostawców (B5)."
  type        = map(string)
  sensitive   = true

  validation {
    condition     = alltrue([for key in ["DATABASE_URL", "NEXUS_DATA_ENCRYPTION_KEYS"] : contains(keys(var.assistant_secrets), key)])
    error_message = "assistant_secrets wymaga DATABASE_URL i NEXUS_DATA_ENCRYPTION_KEYS."
  }
}

variable "cup_private_key_pem" {
  description = "Klucz prywatny EC P-256 (PEM) podpisu CUP serwera aktualizacji (B11)."
  type        = string
  sensitive   = true

  validation {
    condition     = can(regex("-----BEGIN (EC )?PRIVATE KEY-----", var.cup_private_key_pem))
    error_message = "cup_private_key_pem musi być kluczem prywatnym w formacie PEM."
  }
}

variable "update_catalog_json" {
  description = "Początkowy katalog wydań przeglądarki (JSON); kolejne wydania publikuje CI."
  type        = string
  default     = "{\"apps\":[]}"

  validation {
    condition     = can(jsondecode(var.update_catalog_json))
    error_message = "update_catalog_json musi być poprawnym JSON."
  }
}
