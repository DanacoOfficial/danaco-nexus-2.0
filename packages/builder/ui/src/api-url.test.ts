import { expect, test } from "vitest";

import { BUILDER_API_PREFIX, builderApiUrl } from "./api-url.ts";

test("dodaje prefiks API do ścieżki", () => {
  expect(builderApiUrl("/sites")).toBe(`${BUILDER_API_PREFIX}/sites`);
});

test("odrzuca ścieżkę bez wiodącego ukośnika", () => {
  expect(() => builderApiUrl("sites")).toThrow(/pojedynczego znaku/);
});

test("odrzuca adres protokołowo względny", () => {
  expect(() => builderApiUrl("//obcy.example/sites")).toThrow(/pojedynczego znaku/);
});

test("odrzuca segment wychodzący poza prefiks", () => {
  expect(() => builderApiUrl("/sites/../../admin")).toThrow(/"\.\."/);
});

test("zachowuje podobne do kropek nazwy plików", () => {
  expect(builderApiUrl("/sites/a..b")).toBe(`${BUILDER_API_PREFIX}/sites/a..b`);
});
