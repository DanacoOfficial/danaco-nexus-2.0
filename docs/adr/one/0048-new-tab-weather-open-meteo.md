<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0048-new-tab-weather-open-meteo.md -->
<!-- Responsibility:   Documents 0048-new-tab-weather-open-meteo.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0048: Pogoda na nowej karcie — Open-Meteo pobierane bezpośrednio przez przeglądarkę

- Status: przyjęta
- Data: 2026-10-01
- Zmienia: ADR-0034 (brak sieci przy otwarciu nowej karty), ADR-0010 (domyślnie bez zapytań do usług
  zewnętrznych) — w zakresie plakietki pogody

## Kontekst

Zatwierdzony projekt okna (ADR-0047) ma na nowej karcie plakietkę pogody (temperatura, miasto, ostrzeżenie
o opadach). Rozważane źródła: Open-Meteo przez serwer Nexus One (adres IP użytkownika nie trafia do usługi
zewnętrznej), Open-Meteo bezpośrednio, brak pogody.

## Decyzja (właściciel, 2026-10-01)

- Open-Meteo bezpośrednio: proces przeglądarki (WebUI bez sieci, ADR-0026) wysyła zapytania do
  `api.open-meteo.com` (prognoza) i `geocoding-api.open-meteo.com` (wyszukanie miasta). Usługa widzi adres IP
  użytkownika i współrzędne miasta.
- Bez geolokalizacji: miasto wybiera użytkownik w „Dostosuj”; do tego czasu plakietka zaprasza do wyboru miasta
  i nie wysyła żadnych zapytań. Wyłączenie plakietki w „Dostosuj” zatrzymuje zapytania.
- Odświeżanie najwyżej co 30 min (pamięć podręczna w procesie przeglądarki); brak danych lub błąd — plakietka
  znika, bez zastępczych wartości.
- Licencja danych CC BY 4.0: podpis „Dane pogodowe: Open-Meteo.com” w „Dostosuj” i w podpowiedzi plakietki.

## Konsekwencje

- Pierwsze wyrenderowanie nowej karty nie czeka na pogodę (plakietka dochodzi po odpowiedzi).
- Polityka prywatności produktu musi wymieniać Open-Meteo jako odbiorcę adresu IP przy włączonej pogodzie.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
