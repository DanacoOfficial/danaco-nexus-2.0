// Nexus One — odczyt odpowiedzi Open-Meteo dla plakietki pogody (ADR-0048).

#include "nexus/browser/weather/weather_parser.h"

#include <cmath>
#include <string_view>

namespace nexus::weather {

namespace {

std::string StringOrEmpty(const base::DictValue& dict, std::string_view key) {
  const std::string* value = dict.FindString(key);
  return value ? *value : std::string();
}

// Godzina „HH:00” z czasu lokalnego Open-Meteo „2026-10-01T16:00”; inny format — pusta.
std::string HourOf(const std::string& time) {
  const size_t separator = time.find('T');
  return separator == std::string::npos || time.size() < separator + 6
             ? std::string()
             : time.substr(separator + 1, 5);
}

}  // namespace

std::vector<City> ParseCities(const base::Value& response) {
  std::vector<City> cities;
  const base::DictValue* dict = response.GetIfDict();
  const base::ListValue* results = dict ? dict->FindList("results") : nullptr;
  if (!results) {
    return cities;
  }
  for (const base::Value& item : *results) {
    const base::DictValue* entry = item.GetIfDict();
    if (!entry) {
      continue;
    }
    const std::optional<double> latitude = entry->FindDouble("latitude");
    const std::optional<double> longitude = entry->FindDouble("longitude");
    City city;
    city.name = StringOrEmpty(*entry, "name");
    if (city.name.empty() || !latitude || !longitude) {
      continue;
    }
    city.region = StringOrEmpty(*entry, "admin1");
    city.country = StringOrEmpty(*entry, "country");
    city.latitude = *latitude;
    city.longitude = *longitude;
    cities.push_back(std::move(city));
  }
  return cities;
}

std::optional<Conditions> ParseConditions(const base::Value& response) {
  const base::DictValue* dict = response.GetIfDict();
  const base::DictValue* current = dict ? dict->FindDict("current") : nullptr;
  if (!current) {
    return std::nullopt;
  }
  const std::optional<double> temperature =
      current->FindDouble("temperature_2m");
  const std::optional<int> code = current->FindInt("weather_code");
  const std::string* now = current->FindString("time");
  if (!temperature || !code || !now) {
    return std::nullopt;
  }
  Conditions conditions;
  conditions.temperature = static_cast<int>(std::lround(*temperature));
  conditions.code = *code;

  const base::DictValue* hourly = dict->FindDict("hourly");
  const base::ListValue* times = hourly ? hourly->FindList("time") : nullptr;
  const base::ListValue* chances =
      hourly ? hourly->FindList("precipitation_probability") : nullptr;
  // Czas Open-Meteo ma postać „RRRR-MM-DDTGG:MM”; inny format — bez ostrzeżenia o opadach.
  if (!times || !chances || now->size() != 16) {
    return conditions;
  }
  // Godzina bieżąca: czas `current` zaokrąglony w dół do pełnej godziny („2026-10-01T09:45” → „…T09:00”).
  const std::string current_hour = now->substr(0, now->size() - 2) + "00";
  for (size_t i = 0; i < times->size() && i < chances->size(); ++i) {
    const std::string* time = (*times)[i].GetIfString();
    const std::optional<int> chance = (*chances)[i].GetIfInt();
    if (time && chance && *time >= current_hour &&
        *chance >= kRainProbabilityThreshold) {
      conditions.rain_from = HourOf(*time);
      break;
    }
  }
  return conditions;
}

}  // namespace nexus::weather
