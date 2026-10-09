# dokumentacja/obszary

## Cel
Opisy obszarów Nexus 2.0 bez własnego elementu `<element>/kod`: szkielety dawnych repozytoriów GitHub `nexus-content`, `nexus-environments`, `nexus-marketing`, `nexus-models` i `nexus-operations` (stan z 05.10.2026, przeniesione 09.10.2026 przed usunięciem tych repozytoriów). Każdy podkatalog zawiera README obszaru i opisy katalogów z modelu Vercel/Turborepo; nazwy czyta się według rozstrzygnięcia 28 pkt 4 w `../architektura-nexus.md`.

## Kto korzysta
Właściciel i konta `admin`, `agent` przy planowaniu obszarów, które nie mają jeszcze elementu z kodem.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | ten opis katalogu | sesja `admin` 3c1783df | tak |
| `nexus-content/` | pomoc, blog, e-maile, teksty prawne, tłumaczenia | orkiestracja Nexus 2.0 | tak |
| `nexus-environments/` | deklaracja środowisk i kanałów wydań | orkiestracja Nexus 2.0 | tak |
| `nexus-marketing/` | media społecznościowe, kampanie, karty sklepów, filmy | orkiestracja Nexus 2.0 | tak |
| `nexus-models/` | katalog modeli AI, licencje, sumy kontrolne, ewaluacje | orkiestracja Nexus 2.0 | tak |
| `nexus-operations/` | Caddy, systemd, DNS, runnery, monitoring, runbooki | orkiestracja Nexus 2.0 | tak |

## Sprzątanie
Obszar przenosi się do elementu `<element>/kod`, gdy powstanie jego kod; wtedy podkatalog usuwa się stąd.
