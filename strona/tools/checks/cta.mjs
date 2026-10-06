import { existsSync } from "node:fs";
import { join } from "node:path";
import { distDirectory, finish, inputsDirectory, productsPath, readJson } from "./shared.mjs";
import { loadPages } from "./html.mjs";

const LOGIN_PATH = "/api/home/v1/auth/login";
const ALLOWED = new Set(["screen", "plan", "app", "tier", "source", "return_to"]);
const FORBIDDEN_NAMES = ["aplikacja", "zrodlo", "powrot"];
const SOURCE = /^witryna-[a-z0-9-]{1,72}$/;
const EXTRA_IDS = ["agent", "ai", "memory", "workspace", "builder", "studio", "video", "audio", "agents"];

const products = readJson(productsPath);
const appIds = new Set([products.home.id, ...products.aplikacje.map((entry) => entry.id), ...EXTRA_IDS]);
const pricingPath = join(inputsDirectory, "pricing.json");
const tiers = existsSync(pricingPath) ? new Set((readJson(pricingPath).premium?.plans ?? []).map((plan) => plan.code)) : null;

function queryErrors(params) {
  const errors = [];
  for (const [name, value] of params) {
    if (FORBIDDEN_NAMES.includes(name)) errors.push(`zakazana nazwa parametru ${name}`);
    else if (!ALLOWED.has(name)) errors.push(`parametr spoza listy: ${name}`);
    else if (name === "screen" && !["login", "register"].includes(value)) errors.push(`screen=${value}`);
    else if (name === "plan" && !["free", "premium"].includes(value)) errors.push(`plan=${value}`);
    else if (name === "app" && !appIds.has(value)) errors.push(`app=${value} spoza rejestru`);
    else if (name === "source" && !SOURCE.test(value)) errors.push(`source=${value}`);
    else if (name === "tier" && (params.get("plan") !== "premium" || (tiers && !tiers.has(value)))) errors.push(`tier=${value} poza planem premium albo cennikiem`);
    else if (name === "return_to" && !/^(\/|https:\/\/)/.test(value)) errors.push(`return_to=${value}`);
  }
  return errors;
}

const errors = [];
let links = 0;
for (const page of loadPages(distDirectory())) {
  for (const anchor of page.root.querySelectorAll("a[href]")) {
    const href = anchor.getAttribute("href");
    if (/^(https?:\/\/[^/]+)?\/zaloguj/.test(href)) errors.push(`${page.path}: odsyłacz do ekranu logowania ${href}`);
    if (!href.includes(LOGIN_PATH)) continue;
    links += 1;
    const params = new URL(href, "https://example.invalid").searchParams;
    for (const problem of queryErrors(params)) errors.push(`${page.path}: ${problem}`);
    if (params.get("screen") === "register" && !params.has("source")) errors.push(`${page.path}: rejestracja bez parametru source`);
  }
}
finish("cta-parameters", errors, `${links} odsyłaczy do trasy wezwań, parametry poprawne`);
