<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/billing/pricing-facts.md -->
<!-- Responsibility:   Documents pricing-facts.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->

# Fakty o planach

Plik generowany poleceniem `python -m nexus_billing.catalog.facts --write` z `pricing.json` i `tiers.yaml`. Nie edytuj go ręcznie.

Wersja katalogu: 2026-10-04. Ceny netto; VAT 23%; płatność roczna to 11 × cena miesięczna.

## Ceny

| Plan | Kod | Netto / miesiąc | Brutto / miesiąc | Netto / rok | Brutto / rok |
|---|---|---|---|---|---|
| Nexus Free | `free` | 0,00 zł | 0,00 zł | 0,00 zł | 0,00 zł |
| Personal Standard | `standard` | 8,50 zł | 10,46 zł | 93,50 zł | 115,01 zł |
| Personal Premium | `premium` | 89,00 zł | 109,47 zł | 979,00 zł | 1 204,17 zł |
| Professional | `professional` | 249,00 zł | 306,27 zł | 2 739,00 zł | 3 368,97 zł |
| Business | `business` | 449,00 zł | 552,27 zł | 4 939,00 zł | 6 074,97 zł |
| Ultra AI | `ultra` | 889,00 zł | 1 093,47 zł | 9 779,00 zł | 12 028,17 zł |

## Zakres pracy Agenta względem Personal Premium

| Plan | Krotność |
|---|---|
| Personal Premium | ×1 |
| Professional | ×5 |
| Business | ×5 |
| Ultra AI | ×20 |

## Limity

### Nexus Free

| Klucz | Wartość |
|---|---|
| `agents.automations` | 0 |
| `calendar.calendars` | 10 |
| `chat.attachment_max_bytes` | 10485760 |
| `chat.group_members` | 50 |
| `contacts.entries` | 5000 |
| `home.devices` | 5 |
| `mail.aliases` | 0 |
| `mail.bytes` | 52428800 |
| `mail.mailboxes` | 1 |
| `mail.send_per_day` | 100 |
| `search.web_per_day` | 200 |
| `storage.bytes` | 0 |
| `wallet.files_bytes` | 10485760 |
| `wallet.passes` | 100 |

### Personal Standard

| Klucz | Wartość |
|---|---|
| `agents.automations` | 0 |
| `calendar.calendars` | 10 |
| `chat.attachment_max_bytes` | 104857600 |
| `chat.group_members` | 50 |
| `contacts.entries` | 5000 |
| `home.devices` | 10 |
| `mail.mailboxes` | 1 |
| `mail.send_per_day` | 300 |
| `search.web_per_day` | 500 |
| `storage.bytes` | 104857600 |
| `wallet.passes` | 100 |

### Personal Premium

| Klucz | Wartość |
|---|---|
| `agents.automations` | 20 |
| `calendar.calendars` | 10 |
| `chat.attachment_max_bytes` | 104857600 |
| `chat.group_members` | 50 |
| `contacts.entries` | 5000 |
| `home.devices` | 10 |
| `mail.mailboxes` | 1 |
| `mail.send_per_day` | 500 |
| `storage.bytes` | 1073741824 |
| `wallet.passes` | 100 |

### Professional

| Klucz | Wartość |
|---|---|
| `agents.automations` | 100 |
| `calendar.calendars` | 10 |
| `chat.attachment_max_bytes` | 104857600 |
| `chat.group_members` | 50 |
| `contacts.entries` | 5000 |
| `home.devices` | 20 |
| `mail.mailboxes` | 1 |
| `mail.send_per_day` | 1000 |
| `storage.bytes` | 2147483648 |
| `wallet.passes` | 100 |

### Business

| Klucz | Wartość |
|---|---|
| `agents.automations` | 100 |
| `calendar.calendars` | 10 |
| `chat.attachment_max_bytes` | 104857600 |
| `chat.group_members` | 50 |
| `contacts.entries` | 5000 |
| `home.devices` | 20 |
| `mail.custom_domain` | True |
| `mail.mailboxes` | 1 |
| `mail.send_per_day` | 1000 |
| `org.shared_services` | True |
| `storage.bytes` | 4294967296 |
| `wallet.passes` | 100 |

### Ultra AI

| Klucz | Wartość |
|---|---|
| `agents.automations` | 100 |
| `calendar.calendars` | 10 |
| `chat.attachment_max_bytes` | 104857600 |
| `chat.group_members` | 50 |
| `contacts.entries` | 5000 |
| `home.devices` | 20 |
| `mail.mailboxes` | 1 |
| `mail.send_per_day` | 1000 |
| `storage.bytes` | 2147483648 |
| `wallet.passes` | 100 |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
