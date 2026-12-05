<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           services/platform-server/tests/billing_secrets/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# services/platform-server/tests/billing_secrets

## Cel
Testy polecenia `python -m server.secrets` dla sekretów składnika billing: wymagania audytu 06 wobec zapisu sekretów Stripe (naprawa `deploy/zapisz-stripe.sh`), rotacja sekretu webhooka Stripe, wzorce wartości z manifestu składnika i restart po zapisie.

## Kto korzysta
Agenci budowy Nexus 2.0, `pytest` w `services/platform-server/`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `test_billing_stripe.py` | `umask 077`, odmowa konta innego niż root (kod 2), podmiana dowiązania, znaki `$`, `` ` ``, `\`, `"` (kod 4), właściciel root i prawa 0600, brak prawa do restartu (kod 3), brak sekretu w wyjściu | danaco-official | tak |
| `test_webhook_rotation.py` | `zaloz`, `rotuj`, `usun` dla `stripe-webhook-secret`, wzorce manifestu, restart i `GET /health/ready` | danaco-official | tak |

## Sprzątanie
Pliki tymczasowe testów leżą w `tmp_path` pytest i znikają razem z nim.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
