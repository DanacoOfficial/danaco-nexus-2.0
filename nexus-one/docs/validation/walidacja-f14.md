# Walidacja F14 — macierz wymagań i dowodów

Każde wymaganie PRD ma polecenie, które potwierdza jego spełnienie, albo wskazanie blokady zewnętrznej
(`BLOCKERS.md`). Kolumna „Stan” odnosi się do ostatniego uruchomienia zapisanego w `PROGRESS.md`.

| Wymaganie | Dowód (polecenie / test) | Stan |
|---|---|---|
| BR-1 standardy, Site Isolation, sandbox | budowa na niezmienionym silniku Chromium 154; łatki nie dotykają `content/` ani sandboxa (przegląd `patches/`) | spełnione |
| BR-2 strony `nexus://` | `test/e2e/nexus-scheme.mjs`, `newtab.mjs`, `workspaces.mjs`, `assistant-panel.mjs`, `sidebar-panel.mjs` | spełnione dla New Tab, Workspaces, Assistant, logowania, Cloud i Collections (pełne strony panelu Nexus, ADR-0038); Settings, History, Bookmarks, Downloads, Passwords — strony Chromium pod aliasem |
| BR-3 sidebar | `assistant-panel.mjs`, `native-side-panels.mjs`, `sidebar-panel.mjs`, `sidebar-shortcuts.mjs` (Xvfb, łatka 0011, ADR-0038) | spełnione: asystent; zakładki i lista czytelnicza (panele Chromium); historia, chmura, notatki i kolekcje (panel Nexus z danymi w Nexus Cloud); zmiana szerokości i przypinanie z Chromium; skróty Alt+Shift+K/S |
| BR-4 profile | `family-policy.mjs` (łatka 0010, ADR-0037); testy Account `families.test.ts` | spełnione: zasady rodzica blokują strony spoza listy w przeglądarce dziecka |
| BR-5 Workspaces | `workspaces.mjs`; synchronizacja typu `SAVED_TAB_GROUP` przez serwer Sync | spełnione |
| BR-6 rozszerzenia MV3, CWS | Chromium bez zmian w rozszerzeniach (ADR-0008); `extension-cws.mjs` | spełnione: uBlock Origin Lite (MV3) pobrane z Chrome Web Store i włączone — instalacja wymuszona zasadą organizacji |
| BR-7 hasła, passkeys E2E | fraza synchronizacji obowiązkowa (ADR-0014); `sync-two-profiles.mjs` (zakładki i hasła) | spełnione: zakładka i hasło z profilu A pojawiają się w profilu B (fraza synchronizacji) |
| BR-8 aktualizacje | serwer aktualizacji (96,0% pokrycia `./internal/...`, pomiar 2026-09-30), `update-server` testy CUP; klient z kluczem CUP | walidacja end-to-end z budową oficjalną — B11 |
| AC-1..AC-4 | testy usługi Account (99 testów, ≥ 95% gałęzi), portal (51 testów), E2E portalu | spełnione; OAuth dostawców i Stripe na atrapach — B6, B9 |
| SY-1, SY-2 | `sync-two-profiles.mjs` | spełnione: zakładka, hasło, ustawienie, otwarta karta i workspace z profilu A w profilu B; dane szyfrowane frazą (ADR-0014); bez GCM — odpytywanie z interwałem z serwera (ADR-0041) |
| CL-1..CL-3 | testy Cloud (35), ClamAV EICAR, SSE-KMS | spełnione; CL-3 w przeglądarce: `cloud-backup.mjs` — zapis pobranego pliku w `Nexus/Pobrane`, kopia profilu szyfrowana frazą synchronizacji (NXBK1), odrzucenie błędnej frazy, przywrócenie zakładek i ustawień (ADR-0040); `nexus_unittests` — format NXBK1 |
| AS-1..AS-4 | testy Assistant (36), `assistant-panel.mjs`, `assistant-local.mjs` | spełnione; prawdziwi dostawcy — B5 |
| NF-1 zimny start | `perf-metrics.mjs` | spełnione: 243 ms w budowie `linux_x64_perf` (Edge 289 ms; budżet 2000 ms) |
| NF-2 nowa karta | `newtab.mjs`, `perf-metrics.mjs` (FCP) | spełnione: 40 ms w budowie `linux_x64_perf` (Edge 420 ms), 44–80 ms w budowie deweloperskiej (budżet 300 ms) |
| NF-3 pamięć | `perf-metrics.mjs` na Nexus One i Microsoft Edge 1:1 | spełnione: 640 MB PSS w budowie `linux_x64_perf` (optymalizacje wydania) wobec 945 MB Edge (−32%); budowa deweloperska 1004 MB (`docs/performance/pomiary-f11.md`) |
| NF-4 WCAG 2.2 AA | testy axe design systemu i portalu; `a11y-webui.mjs` (strony WebUI z panelem Nexus i stronami Cloud i Collections, motyw jasny i ciemny) | spełnione: 0 naruszeń serious/critical |
| NF-5 ASVS L2, zero High/Critical | `scripts/security-scan.sh`, `scripts/dast/run-zap.mjs` | spełnione po poprawkach S1–S11 (DAST uwierzytelniony Account i Assistant) |
| NF-6 dostępność, RPO/RTO | `docs/operations/runbook.md` | procedura; weryfikacja na infrastrukturze — B8 |
| NF-7 API p95 < 200 ms | `scripts/load/run-account-load.mjs` (k6, 1000 żądań/s, 60 s) | spełnione: p95 9,3 ms, 0% błędów (`docs/performance/pomiary-f11.md`) |
| NF-8 pl/en | ADR-0035; portal pl/en; strony WebUI pl/en | spełnione |
