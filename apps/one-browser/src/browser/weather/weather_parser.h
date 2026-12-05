// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/weather/weather_parser.h
// Responsibility:   Implements weather_parser.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — odczyt odpowiedzi Open-Meteo dla plakietki pogody nowej karty (ADR-0048): miasta z wyszukiwarki
// geokodowania i bieżąca pogoda z prognozy godzinowej. Funkcje bez sieci i stanu — testy w nexus_unittests.

#ifndef NEXUS_BROWSER_WEATHER_WEATHER_PARSER_H_
#define NEXUS_BROWSER_WEATHER_WEATHER_PARSER_H_

#include <optional>
#include <string>
#include <vector>

#include "base/values.h"

namespace nexus::weather {

struct City {
  std::string name;
  std::string region;
  std::string country;
  double latitude = 0;
  double longitude = 0;
};

struct Conditions {
  int temperature = 0;
  // Kod pogody WMO (0 — bezchmurnie, 61 — deszcz, 95 — burza…).
  int code = 0;
  // Pierwsza dzisiejsza godzina (np. „16:00”) z prawdopodobieństwem opadu co najmniej 50%, licząc od bieżącej
  // godziny; pusta — bez opadów do końca prognozy.
  std::string rain_from;
};

// Prawdopodobieństwo opadu (%), od którego plakietka ostrzega o deszczu.
inline constexpr int kRainProbabilityThreshold = 50;

// Odpowiedź `GET /v1/search` geokodowania; wpisy bez nazwy lub współrzędnych są pomijane.
std::vector<City> ParseCities(const base::Value& response);

// Odpowiedź `GET /v1/forecast` z `current=temperature_2m,weather_code` i
// `hourly=precipitation_probability`; brak wymaganych pól — std::nullopt.
std::optional<Conditions> ParseConditions(const base::Value& response);

}  // namespace nexus::weather

#endif  // NEXUS_BROWSER_WEATHER_WEATHER_PARSER_H_

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
