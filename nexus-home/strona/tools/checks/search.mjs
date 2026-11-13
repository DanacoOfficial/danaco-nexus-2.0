import { existsSync } from "node:fs";
import { join } from "node:path";
import { chromium } from "playwright";
import { distDirectory, finish, inputsDirectory, readJson } from "./shared.mjs";
import { serve } from "./release/serve.mjs";

const TOP_RESULTS = 3;
const KIND_PATHS = { wiedza: "/wiedza", blog: "/blog", strona: "/strony" };
const itemPath = (item) => (item.kind === "pomoc" ? `/pomoc/${item.app}/${item.slug}` : `${KIND_PATHS[item.kind]}/${item.slug}`);

/**
 * Wyszukiwarka /pomoc/szukaj (architektura-witryna.md, rozdział „Centrum pomocy — miejsce i kontrakt treści”): fraza z tytułu każdej indeksowanej pozycji
 * zwraca tę pozycję wśród pierwszych wyników; zapytanie bez trafień daje komunikat, a strona nie zgłasza błędów konsoli.
 */
const contentPath = join(inputsDirectory, "content.json");
const errors = [];
let searched = 0;

if (!existsSync(contentPath)) {
  errors.push("brak inputs/content.json: nie ma z czego sprawdzić wyszukiwarki");
} else {
  const items = readJson(contentPath).items.filter((item) => !item.seo?.noindex);
  const server = await serve(distDirectory());
  const browser = await chromium.launch({ args: ["--no-sandbox"] });
  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
    page.on("console", (message) => { if (["error", "warning"].includes(message.type())) errors.push(`konsola: ${message.text()}`); });
    page.on("pageerror", (error) => errors.push(`błąd strony: ${error.message}`));
    await page.goto(`${server.url}/pomoc/szukaj`, { waitUntil: "networkidle" });
    for (const item of items) {
      searched += 1;
      await page.fill("#search-input", item.title);
      const hrefs = await page.locator("#search-results a").evaluateAll((links) => links.map((link) => link.getAttribute("href")));
      if (!hrefs.slice(0, TOP_RESULTS).includes(itemPath(item))) errors.push(`fraza „${item.title}” nie zwraca pozycji ${itemPath(item)} wśród ${TOP_RESULTS} pierwszych (wyniki: ${hrefs.slice(0, TOP_RESULTS).join(", ") || "brak"})`);
    }
    await page.fill("#search-input", "zzzzqqqq");
    await page.waitForFunction(() => document.getElementById("search-status").textContent.startsWith("Brak wyników"));
    await page.goto(`${server.url}/pomoc/szukaj?q=${encodeURIComponent(items[0].title)}`, { waitUntil: "networkidle" });
    if ((await page.inputValue("#search-input")) !== items[0].title) errors.push("parametr q z adresu nie trafia do pola wyszukiwania");
    if ((await page.locator("#search-results a").count()) === 0) errors.push("parametr q z adresu nie uruchamia wyszukiwania");
  } finally {
    await browser.close();
    server.close();
  }
}
finish("search", errors, `${searched} fraz z tytułów zwraca właściwą pozycję wśród ${TOP_RESULTS} pierwszych wyników`);
