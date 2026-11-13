# platforma/tests/billing_secrets

## Cel
Testy polecenia `python -m server.secrets` dla sekretów składnika billing: wymagania audytu 06 wobec zapisu sekretów Stripe (naprawa `deploy/zapisz-stripe.sh`), rotacja sekretu webhooka Stripe, wzorce wartości z manifestu składnika i restart po zapisie.

## Kto korzysta
Agenci budowy Nexus 2.0, `pytest` w `platforma/`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok „Sekrety (manifest deploy/sekrety.json, LoadCredential w jednostkach, runbook rotacji)” | tak |
| `test_billing_stripe.py` | `umask 077`, odmowa konta innego niż root (kod 2), podmiana dowiązania, znaki `$`, `` ` ``, `\`, `"` (kod 4), właściciel root i prawa 0600, brak prawa do restartu (kod 3), brak sekretu w wyjściu | krok „Sekrety (manifest deploy/sekrety.json, LoadCredential w jednostkach, runbook rotacji)” | tak |
| `test_webhook_rotation.py` | `zaloz`, `rotuj`, `usun` dla `stripe-webhook-secret`, wzorce manifestu, restart i `GET /health/ready` | krok „Sekrety (manifest deploy/sekrety.json, LoadCredential w jednostkach, runbook rotacji)” | tak |

## Sprzątanie
Pliki tymczasowe testów leżą w `tmp_path` pytest i znikają razem z nim.
