// Nexus One — klient Open-Meteo dla plakietki pogody nowej karty (ADR-0048).

#include "nexus/browser/weather/weather_client.h"

#include <cmath>

#include "base/json/json_reader.h"
#include "base/strings/escape.h"
#include "base/strings/string_number_conversions.h"
#include "base/strings/string_util.h"
#include "chrome/browser/profiles/profile.h"
#include "net/base/load_flags.h"
#include "net/traffic_annotation/network_traffic_annotation.h"
#include "services/network/public/cpp/resource_request.h"
#include "services/network/public/cpp/shared_url_loader_factory.h"
#include "services/network/public/cpp/simple_url_loader.h"
#include "url/gurl.h"

namespace nexus::weather {

namespace {

const char kUserDataKey[] = "nexus_weather_client";
const char kGeocodingUrl[] = "https://geocoding-api.open-meteo.com/v1/search";
const char kForecastUrl[] = "https://api.open-meteo.com/v1/forecast";
constexpr size_t kMaxResponseBytes = 256 * 1024;
constexpr size_t kMaxQueryLength = 100;
constexpr base::TimeDelta kCacheLifetime = base::Minutes(30);

constexpr net::NetworkTrafficAnnotationTag kTrafficAnnotation =
    net::DefineNetworkTrafficAnnotation("nexus_newtab_weather", R"(
      semantics {
        sender: "Nexus One new tab page weather"
        description:
          "Looks up the city chosen by the user and fetches the current "
          "weather and today's precipitation chance for the new tab page."
        trigger:
          "The user searches for a city in Customize, or opens a new tab "
          "with a weather city set (at most once per 30 minutes)."
        data: "City name typed by the user, or the chosen city coordinates."
        destination: OTHER
        destination_other: "Open-Meteo (open-meteo.com)."
      }
      policy {
        cookies_allowed: NO
        setting:
          "Customize on the new tab page: no city set or weather hidden "
          "sends no requests."
        policy_exception_justification: "Owner decision ADR-0048."
      })");

std::unique_ptr<network::SimpleURLLoader> CreateLoader(const GURL& url) {
  auto request = std::make_unique<network::ResourceRequest>();
  request->url = url;
  request->credentials_mode = network::mojom::CredentialsMode::kOmit;
  request->load_flags = net::LOAD_DISABLE_CACHE;
  return network::SimpleURLLoader::Create(std::move(request),
                                          kTrafficAnnotation);
}

std::optional<base::Value> ParseJson(const std::optional<std::string>& body) {
  if (!body) {
    return std::nullopt;
  }
  return base::JSONReader::Read(*body, base::JSON_PARSE_RFC);
}

long Round(double coordinate) {
  return std::lround(coordinate * 100);
}

}  // namespace

// static
WeatherClient* WeatherClient::GetForProfile(Profile* profile) {
  auto* client = static_cast<WeatherClient*>(profile->GetUserData(kUserDataKey));
  if (!client) {
    auto created = std::make_unique<WeatherClient>(profile);
    client = created.get();
    profile->SetUserData(kUserDataKey, std::move(created));
  }
  return client;
}

WeatherClient::WeatherClient(Profile* profile) : profile_(profile) {}
WeatherClient::~WeatherClient() = default;

void WeatherClient::SearchCities(const std::string& query,
                                 const std::string& language,
                                 CitiesCallback callback) {
  const std::string name(base::TrimWhitespaceASCII(query, base::TRIM_ALL));
  if (name.size() < 2 || name.size() > kMaxQueryLength) {
    std::move(callback).Run({});
    return;
  }
  const GURL url(std::string(kGeocodingUrl) + "?count=5&format=json&name=" +
                 base::EscapeQueryParamValue(name, /*use_plus=*/true) +
                 "&language=" +
                 base::EscapeQueryParamValue(language, /*use_plus=*/true));
  loaders_.push_front(CreateLoader(url));
  auto it = loaders_.begin();
  (*it)->DownloadToString(
      profile_->GetURLLoaderFactory().get(),
      base::BindOnce(&WeatherClient::OnCities, weak_factory_.GetWeakPtr(), it,
                     std::move(callback)),
      kMaxResponseBytes);
}

void WeatherClient::OnCities(Loaders::iterator it,
                             CitiesCallback callback,
                             std::optional<std::string> body) {
  loaders_.erase(it);
  const std::optional<base::Value> json = ParseJson(body);
  std::move(callback).Run(json ? ParseCities(*json) : std::vector<City>());
}

void WeatherClient::GetConditions(double latitude,
                                  double longitude,
                                  ConditionsCallback callback) {
  if (!std::isfinite(latitude) || !std::isfinite(longitude) ||
      std::abs(latitude) > 90 || std::abs(longitude) > 180) {
    std::move(callback).Run(std::nullopt);
    return;
  }
  const CacheKey key{Round(latitude), Round(longitude)};
  const auto cached = cache_.find(key);
  if (cached != cache_.end() &&
      base::TimeTicks::Now() - cached->second.fetched < kCacheLifetime) {
    std::move(callback).Run(cached->second.conditions);
    return;
  }
  const GURL url(
      std::string(kForecastUrl) + "?latitude=" +
      base::NumberToString(key.first / 100.0) +
      "&longitude=" + base::NumberToString(key.second / 100.0) +
      "&current=temperature_2m,weather_code"
      "&hourly=precipitation_probability&forecast_days=1&timezone=auto");
  loaders_.push_front(CreateLoader(url));
  auto it = loaders_.begin();
  (*it)->DownloadToString(
      profile_->GetURLLoaderFactory().get(),
      base::BindOnce(&WeatherClient::OnConditions, weak_factory_.GetWeakPtr(),
                     it, key, std::move(callback)),
      kMaxResponseBytes);
}

void WeatherClient::OnConditions(Loaders::iterator it,
                                 CacheKey key,
                                 ConditionsCallback callback,
                                 std::optional<std::string> body) {
  loaders_.erase(it);
  const std::optional<base::Value> json = ParseJson(body);
  std::optional<Conditions> conditions =
      json ? ParseConditions(*json) : std::nullopt;
  // Błąd sieci nie trafia do pamięci podręcznej — następna karta spróbuje ponownie.
  if (conditions) {
    cache_[key] = {base::TimeTicks::Now(), conditions};
  }
  std::move(callback).Run(std::move(conditions));
}

}  // namespace nexus::weather
