// Nexus One — testy odczytu odpowiedzi Open-Meteo (ADR-0048).

#include "nexus/browser/weather/weather_parser.h"

#include "base/json/json_reader.h"
#include "testing/gtest/include/gtest/gtest.h"

namespace nexus::weather {
namespace {

base::Value Json(const char* text) {
  return *base::JSONReader::Read(text, base::JSON_PARSE_RFC);
}

TEST(WeatherParserTest, ParsesCitiesAndSkipsIncompleteEntries) {
  const std::vector<City> cities = ParseCities(Json(R"({"results": [
      {"name": "Gdańsk", "admin1": "Pomorskie", "country": "Polska",
       "latitude": 54.35, "longitude": 18.65},
      {"name": "", "latitude": 1, "longitude": 2},
      {"name": "Bez współrzędnych"},
      "nie słownik",
      {"name": "Gdynia", "latitude": 54, "longitude": 18}]})"));
  ASSERT_EQ(cities.size(), 2u);
  EXPECT_EQ(cities[0].name, "Gdańsk");
  EXPECT_EQ(cities[0].region, "Pomorskie");
  EXPECT_EQ(cities[0].country, "Polska");
  EXPECT_DOUBLE_EQ(cities[0].latitude, 54.35);
  EXPECT_DOUBLE_EQ(cities[1].longitude, 18);
  EXPECT_TRUE(cities[1].region.empty());
}

TEST(WeatherParserTest, CitiesFromUnexpectedResponseAreEmpty) {
  EXPECT_TRUE(ParseCities(Json("[]")).empty());
  EXPECT_TRUE(ParseCities(Json(R"({"generationtime_ms": 1})")).empty());
}

TEST(WeatherParserTest, ParsesConditionsWithFirstRainyHourFromNow) {
  const std::optional<Conditions> conditions = ParseConditions(Json(R"({
      "current": {"time": "2026-10-01T09:45", "temperature_2m": 13.6,
                  "weather_code": 2},
      "hourly": {
        "time": ["2026-10-01T08:00", "2026-10-01T09:00", "2026-10-01T15:00",
                 "2026-10-01T16:00", "2026-10-01T17:00"],
        "precipitation_probability": [90, 10, 49, 70, null]}})"));
  ASSERT_TRUE(conditions);
  EXPECT_EQ(conditions->temperature, 14);
  EXPECT_EQ(conditions->code, 2);
  EXPECT_EQ(conditions->rain_from, "16:00");
}

TEST(WeatherParserTest, NoRainWarningWithoutLikelyPrecipitation) {
  const std::optional<Conditions> dry = ParseConditions(Json(R"({
      "current": {"time": "2026-10-01T09:00", "temperature_2m": -0.4,
                  "weather_code": 0},
      "hourly": {"time": ["2026-10-01T10:00"],
                 "precipitation_probability": [20]}})"));
  ASSERT_TRUE(dry);
  EXPECT_EQ(dry->temperature, 0);
  EXPECT_TRUE(dry->rain_from.empty());

  const std::optional<Conditions> no_hourly = ParseConditions(Json(R"({
      "current": {"time": "2026-10-01T09:00", "temperature_2m": 5,
                  "weather_code": 61}})"));
  ASSERT_TRUE(no_hourly);
  EXPECT_TRUE(no_hourly->rain_from.empty());

  const std::optional<Conditions> odd_time = ParseConditions(Json(R"({
      "current": {"time": "09:00", "temperature_2m": 5, "weather_code": 3},
      "hourly": {"time": ["2026-10-01T10:00"],
                 "precipitation_probability": [80]}})"));
  ASSERT_TRUE(odd_time);
  EXPECT_TRUE(odd_time->rain_from.empty());
}

TEST(WeatherParserTest, MalformedHourIsIgnored) {
  const std::optional<Conditions> conditions = ParseConditions(Json(R"({
      "current": {"time": "2026-10-01T09:00", "temperature_2m": 5,
                  "weather_code": 3},
      "hourly": {"time": ["2026-10-01T1", 7],
                 "precipitation_probability": [80, 90]}})"));
  ASSERT_TRUE(conditions);
  EXPECT_TRUE(conditions->rain_from.empty());
}

TEST(WeatherParserTest, MissingCurrentFieldsGiveNoConditions) {
  EXPECT_FALSE(ParseConditions(Json("[]")));
  EXPECT_FALSE(ParseConditions(Json(R"({"hourly": {}})")));
  EXPECT_FALSE(ParseConditions(
      Json(R"({"current": {"time": "2026-10-01T09:00", "weather_code": 1}})")));
  EXPECT_FALSE(ParseConditions(
      Json(R"({"current": {"time": "2026-10-01T09:00", "temperature_2m": 1}})")));
  EXPECT_FALSE(ParseConditions(
      Json(R"({"current": {"temperature_2m": 1, "weather_code": 1}})")));
}

}  // namespace
}  // namespace nexus::weather
