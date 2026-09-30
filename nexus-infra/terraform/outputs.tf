output "service_urls" {
  description = "Publiczne adresy usług (argumenty GN nexus_*_url budowy przeglądarki)."
  value = {
    account   = "https://${local.hosts.account}"
    sync      = "https://${local.hosts.account}/v1/sync"
    cloud     = "https://${local.hosts.cloud}"
    assistant = "https://${local.hosts.assistant}"
    update    = "https://${local.hosts.updates}/service/update2/json"
  }
}

output "dns_records" {
  description = "Rekordy A do utworzenia w strefie domeny bazowej (dostawca DNS operatora, B8)."
  value       = { for name, host in local.hosts : host => { type = "A", value = var.ingress_address } }
}
