// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/weather/weather_client.h
// Responsibility:   Implements weather_client.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — klient Open-Meteo dla plakietki pogody nowej karty (ADR-0048): wyszukanie miasta i bieżąca
// pogoda z prognozy; odpowiedź prognozy w pamięci profilu przez 30 min, żeby kolejne karty nie pytały usługi.

#ifndef NEXUS_BROWSER_WEATHER_WEATHER_CLIENT_H_
#define NEXUS_BROWSER_WEATHER_WEATHER_CLIENT_H_

#include <list>
#include <map>
#include <memory>
#include <optional>
#include <string>
#include <utility>
#include <vector>

#include "base/functional/callback.h"
#include "base/memory/raw_ptr.h"
#include "base/memory/weak_ptr.h"
#include "base/supports_user_data.h"
#include "base/time/time.h"
#include "nexus/browser/weather/weather_parser.h"

class Profile;

namespace network {
class SimpleURLLoader;
}

namespace nexus::weather {

class WeatherClient : public base::SupportsUserData::Data {
 public:
  using CitiesCallback = base::OnceCallback<void(std::vector<City>)>;
  using ConditionsCallback =
      base::OnceCallback<void(std::optional<Conditions>)>;

  static WeatherClient* GetForProfile(Profile* profile);

  explicit WeatherClient(Profile* profile);
  WeatherClient(const WeatherClient&) = delete;
  WeatherClient& operator=(const WeatherClient&) = delete;
  ~WeatherClient() override;

  // `language` — kod języka nazw miast (np. „pl”).
  void SearchCities(const std::string& query,
                    const std::string& language,
                    CitiesCallback callback);
  void GetConditions(double latitude,
                     double longitude,
                     ConditionsCallback callback);

 private:
  using Loaders = std::list<std::unique_ptr<network::SimpleURLLoader>>;
  // Współrzędne zaokrąglone do 0,01° (ok. 1 km) — klucz pamięci podręcznej.
  using CacheKey = std::pair<long, long>;
  struct CacheEntry {
    base::TimeTicks fetched;
    std::optional<Conditions> conditions;
  };

  void OnCities(Loaders::iterator it,
                CitiesCallback callback,
                std::optional<std::string> body);
  void OnConditions(Loaders::iterator it,
                    CacheKey key,
                    ConditionsCallback callback,
                    std::optional<std::string> body);

  raw_ptr<Profile> profile_;
  Loaders loaders_;
  std::map<CacheKey, CacheEntry> cache_;
  base::WeakPtrFactory<WeatherClient> weak_factory_{this};
};

}  // namespace nexus::weather

#endif  // NEXUS_BROWSER_WEATHER_WEATHER_CLIENT_H_

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
