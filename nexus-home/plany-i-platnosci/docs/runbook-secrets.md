<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# Runbook: sekrety nexus-billing

Sekrety składnika zapisuje wyłącznie platforma (`platforma/apps/server/secrets.py`) poleceniem `python -m server.secrets` (jako root, bez `sudo` w środku). Manifest `deploy/secrets.json` wskazuje nazwy plików, wzorce wartości i jednostki, które je ładują; jednostki dostają je przez `LoadCredential=` i czytają z `$CREDENTIALS_DIRECTORY`. Sekretów nie ma w `*.env`, w repozytorium ani w dzienniku. Wartość wpisuje się w terminalu bez echa albo przekazuje przez standardowe wejście; nie podaje się jej jako argumentu.

Środowisko: `--srodowisko produkcja|test|przedsionek` (domyślnie `produkcja`). Po zapisie polecenie restartuje `danaco-nexus-billing[-test|-staging].target` i czeka na `GET /health/ready`; `--bez-restartu` pomija restart.

## Kody wyjścia

| Kod | Znaczenie | Co zrobić |
|---|---|---|
| 0 | zapisano i składnik gotowy | nic |
| 1 | kontrola `sprawdz` wykryła błędy | poprawić wskazane pliki |
| 2 | konto inne niż root, błąd użycia albo niepoprawny manifest | uruchomić jako root, sprawdzić argumenty |
| 3 | sekret zapisano, brak prawa do restartu | zrestartować target kontem z takim prawem |
| 4 | wartość odrzucona (`$`, `` ` ``, `\`, `"`, spacja, nowy wiersz albo niezgodna ze wzorcem); nic nie zapisano | skopiować wartość z panelu Stripe jeszcze raz |
| 5 | sekret zapisano, składnik nie wstał po restarcie | `journalctl -u danaco-nexus-billing`, kontrola `GET /health/ready` |

## Pierwsze założenie

1. `server.secrets zaloz billing stripe-secret-key` (klucz ograniczony `rk_live_…` na produkcji, `rk_test_…` w pozostałych środowiskach).
2. `server.secrets zaloz billing stripe-webhook-secret` (`whsec_…` punktu webhooka danego środowiska). Plik `stripe-webhook-secret-previous` powstaje od razu z tą samą wartością, bo jednostka ładuje go zawsze, a systemd nie uruchomi usługi bez pliku.
3. `server.secrets sprawdz billing --srodowisko <środowisko>` kończy się wierszem `OK`.

## Rotacja klucza API (co 12 miesięcy i po każdym podejrzeniu wycieku)

1. W panelu Stripe utworzyć nowy klucz ograniczony z tymi samymi uprawnieniami.
2. `server.secrets rotuj billing stripe-secret-key`.
3. Sprawdzić, że `/health/ready` jest zielone i podaje właściwy tryb.
4. Dopiero potem unieważnić stary klucz w panelu Stripe.

## Rotacja sekretu webhooka (okres nakładania do 24 godzin)

1. W panelu Stripe wykonać „roll secret” z okresem nakładania.
2. `server.secrets rotuj billing stripe-webhook-secret`: bieżąca wartość przechodzi do `stripe-webhook-secret-previous`, a weryfikator akceptuje podpis zgodny z którymkolwiek z dwóch sekretów.
3. Po końcu okresu nakładania: `server.secrets usun billing stripe-webhook-secret-previous`. Poprzedni sekret zostaje zrównany z bieżącym, więc podpis starym sekretem jest odrzucany.

## Kontrola

`server.secrets sprawdz billing` sprawdza obecność plików z manifestu, prawa 0600 i 0700, właściciela, wiek względem okresu rotacji i brak wartości sekretów w `*.env`. Okres rotacji kluczy Stripe to 365 dni.

## Czego nie robić

- Nie zapisywać sekretów ręcznie ani skryptem `deploy/*.sh`: zapis atomowy, `umask 077` i kontrola konta są tylko w `server.secrets`.
- Nie podawać wartości w poleceniu, w zgłoszeniu ani w czacie.
