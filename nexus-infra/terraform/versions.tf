# Nexus Platform — wdrożenie na istniejący klaster Kubernetes (ADR-0032). Klaster, bazy PostgreSQL, Redis
# i magazyn S3 dostarcza operator infrastruktury (B8); ten moduł łączy je z usługami Nexus.
terraform {
  required_version = ">= 1.9.0"

  required_providers {
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 2.36"
    }
    helm = {
      source  = "hashicorp/helm"
      version = "~> 2.17"
    }
  }
}

provider "kubernetes" {
  config_path    = var.kubeconfig_path
  config_context = var.kube_context
}

provider "helm" {
  kubernetes {
    config_path    = var.kubeconfig_path
    config_context = var.kube_context
  }
}
