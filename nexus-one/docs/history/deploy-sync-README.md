# Serwer Sync Nexus One na danaco-nexus

Tryb Sync `nexus-account` (`dist/sync-main.js`, ADR-0042) za Caddy hosta, w konwencji Danaco Nexus: niezmienne
wydanie, jednostka systemd z szablonu, przedsionek przed produkcją.

| Etap | Jednostka | Port | Adres publiczny | Wystawca tokenów |
|---|---|---|---|---|
| przedsionek | `nexus-one-sync-przedsionek` | 127.0.0.1:8970 | `https://test.danaco-nexus.pl/nexus-one/sync/` | `https://test.danaco-nexus.pl` |
| produkcja | `nexus-one-sync` (niezałożona; etap Nexusa „Dostawca OIDC i API Nexusa” na produkcji od 01.10.2026, sekret `/etc/danaco/nexus-one/sync-sekret`) | 127.0.0.1:8960 | `https://api.danaco-nexus.pl/nexus-one/sync/` | `https://danaco-nexus.pl` |

Pliki serwera (poza repozytorium): `/etc/danaco/nexus-one/sync-db*.env` (baza, zakłada Nexus),
`sync-test.env` (`NEXUS_DATA_ENCRYPTION_KEYS`, root 0640), `sync-sekret-test` (sekret `X-Nexus-One-Sekret`,
root:nexus-one-sync 0640; kopię zapisuje Nexus: `deploy/nexus-one/sekret-sync.sh [--przedsionek] zaloz|rotuj|kopiuj`;
serwer czyta sekret przy starcie, a skrypt Nexusa po `zaloz`/`rotuj` wykonuje `systemctl try-restart` jednostki
Sync — `nexus-one-sync` albo z `--przedsionek` `nexus-one-sync-przedsionek`; inna nazwa w `NEXUS_ONE_SYNC_JEDNOSTKA`). Konto systemowe `nexus-one-sync` (grupa
`danaco-nexus` — gniazdo PostgreSQL 5433).

```bash
sync/wydanie.sh przedsionek                     # wydanie z zatwierdzonego kodu nexus-account → etap
sync/renderuj.sh przedsionek | sudo tee /etc/systemd/system/nexus-one-sync-przedsionek.service >/dev/null
sudo systemctl daemon-reload && sudo systemctl restart nexus-one-sync-przedsionek
curl -s https://test.danaco-nexus.pl/nexus-one/sync/health/ready
```

Przeglądarka: `nexus_sync_url = <adres publiczny>v1/sync` (Caddy zdejmuje prefiks `/nexus-one/sync`).
