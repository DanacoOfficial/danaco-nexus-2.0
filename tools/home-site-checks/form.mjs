// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-checks/form.mjs
// Responsibility:   Implements form.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { chromium } from "playwright";
import { distDirectory, finish, readJson, root } from "./shared.mjs";
import { serve } from "./release/serve.mjs";
import { join } from "node:path";

const site = readJson(join(root, "apps/home-site/src/data/site.json"));
const ENDPOINT = site.api.contact;
const FIELDS = ["name", "email", "subject", "message", "page", "app"];
const VALID = { name: "Anna Kowalska", email: "anna@example.com", subject: "Pytanie o konto", message: "Dzień dobry, chciałabym zapytać o założenie konta." };

const results = [];
const check = (name, passed, detail = "") => results.push({ name, passed, detail });

const server = await serve(distDirectory());
const browser = await chromium.launch({ args: ["--no-sandbox"] });
const consoleErrors = [];

/** Strona /contact z podstawionym API; `reply` dostaje żądanie i zwraca { status, body }. */
async function open(reply, query = "") {
  const context = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const page = await context.newPage();
  const requests = [];
  page.on("pageerror", (error) => consoleErrors.push(error.message));
  page.on("console", (message) => { if (message.type() === "error") consoleErrors.push(message.text()); });
  await page.route(`**${ENDPOINT}`, async (route) => {
    const request = route.request();
    requests.push({ headers: request.headers(), body: request.postData() });
    const { status = 201, body = { ok: true }, delay = 0 } = reply?.(request) ?? {};
    if (delay) await new Promise((resolve) => setTimeout(resolve, delay));
    await route.fulfill({ status, contentType: status === 201 ? "application/json" : "application/problem+json", body: JSON.stringify(body) });
  });
  await page.goto(`${server.url}/contact${query}`, { waitUntil: "networkidle" });
  return { page, requests, close: () => context.close() };
}

async function fill(page, values) {
  for (const [name, value] of Object.entries(values)) await page.fill(`[name="${name}"]`, value);
}

const visible = (page, selector) => page.locator(selector).isVisible();

try {
  {
    const { page, requests, close } = await open();
    const names = await page.$$eval("[data-contact-form] [name]", (nodes) => nodes.map((node) => node.name));
    check("pola formularza: name, email, subject, message, strona, aplikacja", FIELDS.every((field) => names.includes(field)), names.join(","));
    const unlabeled = await page.$$eval("[data-contact-form] input:not([name=strona]), [data-contact-form] select, [data-contact-form] textarea", (nodes) => nodes.filter((node) => !document.querySelector(`label[for="${node.id}"]`)).map((node) => node.name));
    check("każde widoczne pole ma etykietę", unlabeled.length === 0, unlabeled.join(","));
    const trap = await page.$eval("[name=strona]", (node) => ({ tab: node.tabIndex, hidden: node.closest("[aria-hidden=true]") !== null, auto: node.autocomplete }));
    check("pole-pułapka poza kolejnością Tab, ukryte dla czytników", trap.tab === -1 && trap.hidden && trap.auto === "off");
    check("pole-pułapka poza widocznym obszarem", (await page.$eval("[name=strona]", (node) => node.getBoundingClientRect().right)) < 0);
    const maxima = await page.$$eval("[name=name], [name=subject], [name=message]", (nodes) => nodes.map((node) => node.maxLength));
    check("limity długości 120, 200, 5000 w polach", maxima.join() === "120,200,5000", maxima.join());

    await page.click("[data-submit]");
    const invalidFields = await page.$$eval('[aria-invalid="true"]', (nodes) => nodes.map((node) => node.name));
    check("pusty formularz: błędy czterech pól, bez żądania", invalidFields.join() === "name,email,subject,message" && requests.length === 0, invalidFields.join(","));
    check("pierwsze błędne pole dostaje fokus", await page.$eval("[name=name]", (node) => node === document.activeElement));
    check("błąd pola jest powiązany z polem (aria-describedby)", await page.$eval("[name=name]", (node) => node.getAttribute("aria-describedby").split(" ").some((id) => document.getElementById(id)?.hasAttribute("data-error-for"))));

    await fill(page, { ...VALID, email: "to-nie-adres" });
    await page.click("[data-submit]");
    check("niepoprawny e-mail odrzucony po stronie przeglądarki", (await page.getAttribute("[name=email]", "aria-invalid")) === "true" && requests.length === 0);
    await fill(page, { email: VALID.email, message: "krótko" });
    await page.click("[data-submit]");
    check("wiadomość krótsza niż 10 znaków odrzucona", (await page.getAttribute("[name=message]", "aria-invalid")) === "true" && requests.length === 0);
    await fill(page, { message: "x".repeat(5000) });
    check("licznik znaków wiadomości", (await page.textContent("[data-message-count]")) === "5000 z 5000");
    await close();
  }
  {
    const { page, requests, close } = await open(() => ({ delay: 300 }), "?app=mail");
    check("adres ?app=mail wybiera aplikację", (await page.inputValue("[name=aplikacja]")) === "mail");
    await fill(page, VALID);
    await page.keyboard.press("Tab");
    await page.focus("[name=subject]");
    await page.keyboard.press("Enter");
    await page.waitForSelector("[data-contact-form][aria-busy=true]", { timeout: 2000 });
    check("w trakcie wysyłania przycisk jest nieaktywny i formularz zajęty", await page.$eval("[data-submit]", (node) => node.disabled));
    await page.evaluate(() => document.querySelector("[data-contact-form]").requestSubmit());
    await page.waitForSelector("[data-form-success]:not([hidden])");
    check("sukces: komunikat i wyczyszczony formularz", (await page.inputValue("[name=message]")) === "" && (await visible(page, "[data-form-success]")));
    check("wysłanie klawiszem Enter działa, jedno żądanie mimo podwójnego zgłoszenia", requests.length === 1, String(requests.length));
    const sent = requests[0];
    const body = JSON.parse(sent.body);
    check("żądanie: POST JSON z nagłówkiem X-Nexus-Request: 1", sent.headers["content-type"].startsWith("application/json") && sent.headers["x-nexus-request"] === "1");
    check("ciało: name, email, subject, message, strona pusta, aplikacja, zrodlo", Object.keys(body).sort().join() === [...FIELDS, "sourceName"].sort().join() && body.page === "" && body.app === "mail" && body.sourceName === `${server.url}/contact` && body.name === VALID.name);
    check("przycisk po zakończeniu znów aktywny", !(await page.$eval("[data-submit]", (node) => node.disabled)));
    await close();
  }
  {
    const { page, requests, close } = await open();
    await fill(page, VALID);
    await page.click("[data-submit]");
    await page.waitForSelector("[data-form-success]:not([hidden])");
    check("bez wyboru aplikacji pole aplikacja ma wartość null", JSON.parse(requests[0].body).app === null);
    await close();
  }
  {
    const { page, close } = await open(() => ({ status: 422, body: { type: "https://danaco-nexus.pl/problemy/validation-failed", status: 422, request_id: "r1", errors: [{ pointer: "/email", detail: "invalid", code: "email" }] } }));
    await fill(page, VALID);
    await page.click("[data-submit]");
    await page.waitForSelector("[data-form-error]:not([hidden])");
    check("422: błąd przy polu wskazanym przez serwer i fokus na nim", (await page.getAttribute("[name=email]", "aria-invalid")) === "true" && (await page.$eval("[name=email]", (node) => node === document.activeElement)));
    check("422: wpisane dane zostają", (await page.inputValue("[name=message]")) === VALID.message);
    await close();
  }
  {
    const { page, close } = await open(() => ({ status: 429, body: { type: "https://danaco-nexus.pl/problemy/too-many-requests", status: 429, request_id: "r2", retry_after_seconds: 42, limit_scope: "ip" } }));
    await fill(page, VALID);
    await page.click("[data-submit]");
    await page.waitForSelector("[data-form-error]:not([hidden])");
    const text = await page.textContent("[data-form-error]");
    check("429: komunikat z czasem oczekiwania po polsku", text.includes("42 s"), text);
    await close();
  }
  for (const status of [403, 500]) {
    const { page, close } = await open(() => ({ status, body: { type: "about:blank", status, request_id: "r3" } }));
    await fill(page, VALID);
    await page.click("[data-submit]");
    await page.waitForSelector("[data-form-error]:not([hidden])");
    const text = await page.textContent("[data-form-error]");
    check(`${status}: ogólny komunikat bez treści technicznych, dane zostają`, text.startsWith("Nie udało się wysłać") && !/\b(403|500|problem|request)/i.test(text) && (await page.inputValue("[name=message]")) === VALID.message);
    await close();
  }
  {
    const context = await browser.newContext();
    const page = await context.newPage();
    await page.route(`**${ENDPOINT}`, (route) => route.abort("failed"));
    await page.goto(`${server.url}/contact`, { waitUntil: "networkidle" });
    await fill(page, VALID);
    await page.click("[data-submit]");
    await page.waitForSelector("[data-form-error]:not([hidden])");
    check("brak połączenia: ogólny komunikat i aktywny przycisk", !(await page.$eval("[data-submit]", (node) => node.disabled)));
    await context.close();
  }
  {
    const context = await browser.newContext({ viewport: { width: 360, height: 800 } });
    const page = await context.newPage();
    await page.goto(`${server.url}/contact`, { waitUntil: "networkidle" });
    check("360 px: brak przewijania poziomego", await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    const small = await page.$$eval("[data-contact-form] input:not([name=strona]), [data-contact-form] select, [data-contact-form] textarea, [data-submit]", (nodes) => nodes.filter((node) => node.getBoundingClientRect().height < 24).length);
    check("cele dotyku co najmniej 24 px (WCAG 2.5.8)", small === 0);
    await context.close();
  }
  check("zero błędów konsoli i wyjątków strony", consoleErrors.filter((text) => !text.includes("Failed to load resource")).length === 0, consoleErrors.join(" | "));
} finally {
  await browser.close();
  server.close();
}

const failed = results.filter((result) => !result.passed);
finish("form", failed.map((result) => `${result.name}${result.detail ? ` (${result.detail})` : ""}`), `${results.length}/${results.length} warunków formularza /contact (100%)`);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
