locals {
  hosts = {
    account   = "account.${var.base_domain}"
    cloud     = "cloud.${var.base_domain}"
    assistant = "assistant.${var.base_domain}"
    updates   = "updates.${var.base_domain}"
  }
  tls_secret = "nexus-tls"
  labels = {
    "app.kubernetes.io/part-of"    = "nexus-platform"
    "app.kubernetes.io/managed-by" = "terraform"
  }
}

resource "kubernetes_namespace_v1" "nexus" {
  metadata {
    name = var.namespace
    labels = merge(local.labels, {
      # Pod Security Admission: usługi Nexus spełniają profil restricted (bez roota, RO rootfs).
      "pod-security.kubernetes.io/enforce" = "restricted"
      "pod-security.kubernetes.io/audit"   = "restricted"
    })
  }
}

# Sekrety usług (existingSecret w wartościach Helm). W środowiskach z menedżerem sekretów (External Secrets,
# Vault) te zasoby zastępuje jego synchronizacja — nazwy obiektów są kontraktem z wykresem.
resource "kubernetes_secret_v1" "account" {
  metadata {
    name      = "nexus-account"
    namespace = kubernetes_namespace_v1.nexus.metadata[0].name
    labels    = local.labels
  }
  data = var.account_secrets
}

resource "kubernetes_secret_v1" "cloud" {
  metadata {
    name      = "nexus-cloud"
    namespace = kubernetes_namespace_v1.nexus.metadata[0].name
    labels    = local.labels
  }
  data = var.cloud_secrets
}

resource "kubernetes_secret_v1" "assistant" {
  metadata {
    name      = "nexus-assistant"
    namespace = kubernetes_namespace_v1.nexus.metadata[0].name
    labels    = local.labels
  }
  data = var.assistant_secrets
}

resource "kubernetes_secret_v1" "update_server" {
  metadata {
    name      = "nexus-update-server"
    namespace = kubernetes_namespace_v1.nexus.metadata[0].name
    labels    = local.labels
  }
  data = {
    "cup.pem" = var.cup_private_key_pem
  }
}

# Katalog wydań: Terraform tworzy obiekt, treść aktualizuje CI po publikacji wydania (ignore_changes).
resource "kubernetes_config_map_v1" "update_catalog" {
  metadata {
    name      = "nexus-update-catalog"
    namespace = kubernetes_namespace_v1.nexus.metadata[0].name
    labels    = local.labels
  }
  data = {
    "catalog.json" = var.update_catalog_json
  }

  lifecycle {
    ignore_changes = [data]
  }
}

# Jeden certyfikat TLS dla wszystkich hostów usług (wspólny Secret ingressów).
resource "kubernetes_manifest" "certificate" {
  manifest = {
    apiVersion = "cert-manager.io/v1"
    kind       = "Certificate"
    metadata = {
      name      = local.tls_secret
      namespace = kubernetes_namespace_v1.nexus.metadata[0].name
      labels    = local.labels
    }
    spec = {
      secretName = local.tls_secret
      dnsNames   = values(local.hosts)
      issuerRef = {
        kind = "ClusterIssuer"
        name = var.cluster_issuer
      }
      privateKey = {
        algorithm      = "ECDSA"
        size           = 256
        rotationPolicy = "Always"
      }
    }
  }
}

resource "helm_release" "platform" {
  name             = "nexus-platform"
  namespace        = kubernetes_namespace_v1.nexus.metadata[0].name
  chart            = var.chart_path
  create_namespace = false
  atomic           = true
  cleanup_on_fail  = true
  timeout          = 900

  values = [yamlencode({
    global = {
      baseDomain = var.base_domain
      imageTag   = var.image_tag
    }
    ingress = {
      tlsSecretName = local.tls_secret
    }
  })]

  depends_on = [
    kubernetes_secret_v1.account,
    kubernetes_secret_v1.cloud,
    kubernetes_secret_v1.assistant,
    kubernetes_secret_v1.update_server,
    kubernetes_config_map_v1.update_catalog,
    kubernetes_manifest.certificate,
  ]
}
