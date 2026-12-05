// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/agent-domain/src/nexus_agent/creative/browser.mjs
// Responsibility:   Implements browser.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

// Sterownik przeglądarki dla agenta: jedno okno Chromium na czas zadania, polecenia
// wierszami JSON na standardowym wejściu, odpowiedzi wierszami JSON na wyjściu.
//
// Agent miał dotąd zrzut ekranu (jednorazowe uruchomienie `playwright screenshot`) i odczyt
// treści strony po HTTP. Nie miał przeglądarki: nie mógł kliknąć, wypełnić pola ani przejść
// dalej, więc wszystko, co jest za formularzem albo za kliknięciem, było dla niego zamknięte.
//
// Strona jest danymi, nie poleceniem — ten sterownik wyłącznie wykonuje to, co przyszło od
// serwera, i odsyła stan. Adresy sprawdza strona pythonowa (ochrona przed SSRF).

import fs from "node:fs";
import net from "node:net";
import path from "node:path";
import readline from "node:readline";
import { pathToFileURL } from "node:url";

// Playwright stoi we wspólnych modułach serwera, a nie obok tego pliku — ESM nie czyta
// NODE_PATH, więc ścieżkę podaje serwer (DANACO_NEXUS_2_PLAYWRIGHT) i importujemy ją wprost. Bez niej:
// moduły globalne tego Node'a (<node>/lib/node_modules), w każdym układzie /danaco-nexus/danaco-programs.
const PLAYWRIGHT =
  process.env.DANACO_NEXUS_2_PLAYWRIGHT ||
  path.join(path.dirname(process.execPath), "..", "lib", "node_modules", "playwright");
const { chromium } = await import(pathToFileURL(path.join(PLAYWRIGHT, "index.mjs")).href);

const DEVICE_SIZES = { phone: [390, 844], tablet: [820, 1180], desktop: [1440, 900] };
const TEXT_LIMIT = 12000;
const ELEMENT_LIMIT = 60;
// Pod obciążeniem (testy równoległe, zajęty host) start Chromium i ładowanie strony trwają dłużej:
// limit można podnieść zmienną DANACO_NEXUS_2_CZAS_AKCJI_MS; domyślnie 20 s.
const ACTION_TIMEOUT_MS = Number(process.env.DANACO_NEXUS_2_ACTION_TIMEOUT_MS) > 0 ? Number(process.env.DANACO_NEXUS_2_ACTION_TIMEOUT_MS) : 20000;

// Podgląd na żywo: ta sama karta, którą steruje agent, jest widoczna dla użytkownika przez sesję
// CDP (Playwright newCDPSession — rura, bez otwartego portu debugowania). Gniazdo uniksowe
// konta (DANACO_NEXUS_2_GNIAZDO_NA_ZYWO) jest jednocześnie rejestrem sesji: zajęte = na koncie działa już
// przeglądarka. Ruch przeglądarki idzie przez pośrednika sieci (DANACO_NEXUS_2_PROXY_URL).
const LIVE_SOCKET = process.env.DANACO_NEXUS_2_LIVE_SOCKET || "";
const PROXY = process.env.DANACO_NEXUS_2_PROXY_URL || "";
const IDLE_MS = Number(process.env.DANACO_NEXUS_2_IDLE_MS) || 10 * 60 * 1000;
const IDLE_CHECK_STEP_MS = Number(process.env.DANACO_NEXUS_2_IDLE_STEP_MS) || 15000;
const HANDBACK_WAIT_MS = Number(process.env.DANACO_NEXUS_2_HANDBACK_WAIT_MS) || 30000;

/** Metody CDP dostępne dla klienta podglądu; reszta jest odrzucana. */
const CDP_METHODS = new Set([
  "Page.enable", "Page.startScreencast", "Page.stopScreencast", "Page.screencastFrameAck", "Page.navigate",
  "Page.reload", "Page.captureScreenshot", "Page.getNavigationHistory", "Page.navigateToHistoryEntry",
  "Input.dispatchMouseEvent", "Input.dispatchKeyEvent", "Input.insertText",
  "Runtime.enable", "Runtime.disable", "Runtime.callFunctionOn",
  "Network.enable", "Network.disable",
  "DOM.enable", "DOM.disable", "DOM.getDocument", "DOM.querySelector", "DOM.pushNodesByBackendIdsToFrontend",
  "DOM.describeNode", "DOM.getOuterHTML", "DOM.getBoxModel", "DOM.resolveNode", "DOM.getNodeForLocation",
  "Overlay.enable", "Overlay.disable", "Overlay.setInspectMode", "Overlay.hideHighlight",
  "CSS.enable", "CSS.disable", "CSS.getComputedStyleForNode",
]);
const CDP_EVENTS = [
  "Page.screencastFrame", "Page.frameNavigated", "Runtime.consoleAPICalled", "Runtime.exceptionThrown",
  "Network.requestWillBeSent", "Network.responseReceived", "Network.loadingFinished", "Network.loadingFailed",
  "Overlay.inspectNodeRequested",
];

let browser = null;
let context = null;
let page = null;
let cdp = null;
let liveServer = null;
const clients = new Set();
let control = "agent"; // agent | user
let waitingForHandback = [];
let lastActivity = Date.now();
let expired = false;
let commandsInProgress = 0; // polecenia agenta w trakcie: sesja z pracującym agentem nie jest bezczynna
let idleTimer = null;

/** Błąd, którego treść ma trafić do agenta bez przeróbek. */
class AgentFacingError extends Error {}

function setControl(state) {
  control = state;
  broadcast({ event: "@control", p: { state } });
  if (state === "agent") {
    const waiting = waitingForHandback;
    waitingForHandback = [];
    for (const resume of waiting) resume();
  }
}

/** Agent czeka, gdy użytkownik ma sterowanie; po limicie dostaje jasną informację. */
async function waitForControl() {
  if (control === "agent") return;
  await new Promise((resume) => {
    waitingForHandback.push(resume);
    setTimeout(resume, HANDBACK_WAIT_MS).unref?.();
  });
  if (control !== "agent") {
    throw new AgentFacingError(
      "Użytkownik przejął sterowanie przeglądarką i jeszcze go nie oddał. Poczekaj chwilę i ponów działanie albo poproś użytkownika o dokończenie czynności.",
    );
  }
}

function broadcast(message) {
  const line = JSON.stringify(message) + "\n";
  for (const client of clients) if (!client.destroyed) client.write(line);
}

function isAlive(socketPath) {
  return new Promise((result) => {
    const attempt = net.connect(socketPath);
    attempt.once("connect", () => { attempt.destroy(); result(true); });
    attempt.once("error", () => result(false));
  });
}

async function claimSocket() {
  if (!LIVE_SOCKET || liveServer) return;
  const occupied = new AgentFacingError(
    "Na tym koncie działa już sesja przeglądarki (jedna sesja na konto). Zamknij ją albo poczekaj, aż wygaśnie po 10 minutach bezczynności.",
  );
  if (fs.existsSync(LIVE_SOCKET)) {
    if (await isAlive(LIVE_SOCKET)) throw occupied;
    fs.rmSync(LIVE_SOCKET, { force: true });
  }
  const server = net.createServer(handleClient);
  await new Promise((ok, error) => {
    server.once("error", (e) => error(e.code === "EADDRINUSE" ? occupied : e));
    server.listen(LIVE_SOCKET, ok);
  });
  fs.chmodSync(LIVE_SOCKET, 0o600);
  liveServer = server;
}

async function releaseSocket() {
  const server = liveServer;
  liveServer = null;
  for (const client of clients) client.destroy();
  clients.clear();
  if (!server) return; // gniazdo należy do innej sesji tego konta — nie ruszamy
  await new Promise((ok) => server.close(ok));
  fs.rmSync(LIVE_SOCKET, { force: true });
}

async function closeSession(reason) {
  broadcast({ event: "@closed", p: { reason } });
  const window = browser;
  browser = context = page = cdp = null;
  setControl("agent");
  if (idleTimer) clearInterval(idleTimer);
  idleTimer = null;
  await releaseSocket();
  await window?.close().catch(() => {});
}

function watchIdle() {
  lastActivity = Date.now();
  idleTimer = setInterval(() => {
    if (!commandsInProgress && Date.now() - lastActivity > IDLE_MS) {
      expired = true;
      void closeSession("idle");
    }
  }, IDLE_CHECK_STEP_MS);
  idleTimer.unref?.();
}

function cleanUpAfterClient() {
  if (clients.size || !cdp) return;
  for (const method of ["Page.stopScreencast", "Overlay.setInspectMode", "Overlay.disable", "Network.disable", "Runtime.disable", "DOM.disable", "CSS.disable"]) {
    cdp.send(method, method === "Overlay.setInspectMode" ? { mode: "none", highlightConfig: {} } : {}).catch(() => {});
  }
  // Nikt nie ogląda — sterowanie wraca do agenta, żeby jego narzędzia nie czekały w nieskończoność.
  if (control !== "agent") setControl("agent");
}

function handleClient(socket) {
  clients.add(socket);
  socket.setEncoding("utf8");
  socket.on("error", () => {});
  socket.on("close", () => { clients.delete(socket); cleanUpAfterClient(); });
  const lines = readline.createInterface({ input: socket });
  lines.on("line", async (line) => {
    let request;
    try { request = JSON.parse(line); } catch { return; }
    const response = { id: request.id };
    try {
      response.result = await clientCommand(socket, request);
    } catch (error) {
      response.error = String(error?.message || error).slice(0, 400);
    }
    if (!socket.destroyed) socket.write(JSON.stringify(response) + "\n");
  });
}

async function clientCommand(socket, { m, p }) {
  switch (m) {
    case "@state":
      return { control, address: page?.url() ?? "", title: page ? await page.title() : "" };
    case "@control":
      lastActivity = Date.now();
      setControl(p?.state === "user" ? "user" : "agent");
      return { control };
    case "@activity":
      lastActivity = Date.now();
      return {};
    case "@close":
      setImmediate(() => closeSession("user"));
      return {};
    default:
      break;
  }
  if (!cdp) throw new Error("Sesja przeglądarki jest zamknięta.");
  if (!CDP_METHODS.has(m)) throw new Error(`Metoda ${m} jest niedostępna.`);
  if (m.startsWith("Input.")) lastActivity = Date.now();
  return cdp.send(m, p ?? {});
}

function forwardEvent(name, p) {
  if (name === "Page.screencastFrame") {
    // Wolny odbiorca: klatkę gubimy tu, ale potwierdzamy ją, żeby Chromium nie wstrzymał strumienia.
    if ([...clients].some((k) => k.writableNeedDrain)) {
      cdp?.send("Page.screencastFrameAck", { sessionId: p.sessionId }).catch(() => {});
      return;
    }
  }
  broadcast({ event: name, p });
}

async function ensurePage(device = "desktop") {
  if (page) return page;
  await claimSocket();
  try {
    browser = await chromium.launch({
      // Pośrednik obejmuje tylko TCP: WebRTC nie może wysyłać UDP (STUN) z pominięciem pośrednika.
      args: ["--no-sandbox", "--force-webrtc-ip-handling-policy=disable_non_proxied_udp"],
      // Cały ruch przez pośrednika sieci z kontrolą adresu; <-loopback> zabiera domyślne
      // omijanie pośrednika dla localhost i 127.0.0.1, więc adresy własne serwera też są odrzucane.
      ...(PROXY ? { proxy: { server: PROXY, bypass: "<-loopback>" } } : {}),
    });
  } catch (error) {
    await releaseSocket();
    throw error;
  }
  const [width, height] = DEVICE_SIZES[device] ?? DEVICE_SIZES.desktop;
  context = await browser.newContext({
    viewport: { width: width, height: height },
    locale: "pl-PL",
    // Bez uprawnień do kamery, mikrofonu i położenia — agent ich nie potrzebuje.
    permissions: [],
  });
  context.setDefaultTimeout(ACTION_TIMEOUT_MS);
  page = await context.newPage();
  cdp = await context.newCDPSession(page);
  for (const name of CDP_EVENTS) cdp.on(name, (p) => forwardEvent(name, p));
  expired = false;
  watchIdle();
  return page;
}

/** Elementy, w które da się kliknąć albo coś wpisać — to jest mapa strony dla modelu. */
async function elements() {
  return page.evaluate((limit) => {
    const visible = (el) => {
      const r = el.getBoundingClientRect();
      return r.width > 2 && r.height > 2 && getComputedStyle(el).visibility !== "hidden";
    };
    const name = (el) =>
      (el.getAttribute("aria-label") || el.innerText || el.value || el.getAttribute("placeholder") || el.getAttribute("title") || "")
        .replace(/\s+/g, " ")
        .trim()
        .slice(0, 80);
    const result = [];
    for (const el of document.querySelectorAll("a[href], button, input, select, textarea, [role=button], [role=link], [role=tab]")) {
      if (!visible(el) || result.length >= limit) continue;
      const kind = el.tagName === "A" ? "odsyłacz" : el.tagName === "INPUT" || el.tagName === "TEXTAREA" ? "pole" : el.tagName === "SELECT" ? "lista" : "przycisk";
      const entry = { kind, name: name(el) };
      if (el.tagName === "A" && el.href) entry.address = el.href.slice(0, 200);
      if (el.tagName === "INPUT") entry.type = el.type;
      if (entry.name) result.push(entry);
    }
    return result;
  }, ELEMENT_LIMIT);
}

async function state(screenshotPath) {
  const text = await page.evaluate((limit) => {
    const root = document.querySelector("main") || document.body;
    return (root.innerText || "").replace(/\n{3,}/g, "\n\n").slice(0, limit);
  }, TEXT_LIMIT);
  const response = {
    ok: true,
    address: page.url(),
    title: await page.title(),
    text,
    elements: await elements(),
  };
  if (screenshotPath) {
    await page.screenshot({ path: screenshotPath, fullPage: false });
    response.screenshot = screenshotPath;
  }
  return response;
}

/** Element wskazany opisem: najpierw rola i nazwa dostępna, potem widoczny tekst, na końcu selektor CSS. */
function locate(description) {
  if (description.startsWith("css=")) return page.locator(description.slice(4)).first();
  return page
    .getByRole("button", { name: description, exact: false })
    .or(page.getByRole("link", { name: description, exact: false }))
    .or(page.getByLabel(description, { exact: false }))
    .or(page.getByPlaceholder(description, { exact: false }))
    .or(page.getByText(description, { exact: false }))
    .first();
}

async function execute(command) {
  if (command.action !== "close") {
    lastActivity = Date.now();
    broadcast({ event: "@agent", p: {} }); // podgląd wie, że agent pracuje (bezczynność liczy też jego polecenia)
    await waitForControl();
    if (command.action !== "open" && !page) {
      throw new AgentFacingError(
        expired
          ? "Sesja przeglądarki wygasła po 10 minutach bezczynności. Otwórz stronę ponownie (browser_open)."
          : "Przeglądarka nie jest otwarta. Najpierw otwórz stronę (browser_open).",
      );
    }
  }
  switch (command.action) {
    case "open": {
      await ensurePage(command.device);
      await page.goto(command.address, { waitUntil: "domcontentloaded", timeout: ACTION_TIMEOUT_MS });
      await page.waitForLoadState("networkidle", { timeout: 8000 }).catch(() => {});
      return state(command.screenshot);
    }
    case "click":
      await locate(command.target).click({ timeout: ACTION_TIMEOUT_MS });
      await page.waitForLoadState("networkidle", { timeout: 8000 }).catch(() => {});
      return state(command.screenshot);
    case "type":
      await locate(command.field).fill(command.text, { timeout: ACTION_TIMEOUT_MS });
      if (command.submit) {
        await page.keyboard.press("Enter");
        await page.waitForLoadState("networkidle", { timeout: 8000 }).catch(() => {});
      }
      return state(command.screenshot);
    case "scroll":
      await page.evaluate((amount) => window.scrollBy(0, amount), command.amount ?? 800);
      return state(command.screenshot);
    case "back":
      await page.goBack({ timeout: ACTION_TIMEOUT_MS });
      return state(command.screenshot);
    case "state":
      return state(command.screenshot);
    case "close":
      await closeSession("agent");
      return { ok: true, closed: true };
    default:
      return { ok: false, error: `Nieznana akcja: ${command.action}` };
  }
}

/** Nieudane wskazanie elementu bez listy tego, co na stronie jest, skazuje model na zgadywanie. */
async function hint() {
  if (!page) return "";
  try {
    const names = (await elements()).map((e) => `${e.kind} „${e.name}”`).slice(0, 25);
    return names.length ? ` Na stronie są: ${names.join(", ")}.` : "";
  } catch {
    return "";
  }
}

const input = readline.createInterface({ input: process.stdin });
for await (const line of input) {
  if (!line.trim()) continue;
  let response;
  commandsInProgress++;
  try {
    response = await execute(JSON.parse(line));
  } catch (error) {
    const message = String(error?.message || error);
    const missingElement = !(error instanceof AgentFacingError) && /Timeout|strict mode|resolved to 0/.test(message);
    response = {
      ok: false,
      error: (missingElement ? "Nie znalazłem takiego elementu na stronie." : message.slice(0, 400)) +
        (missingElement ? await hint() : ""),
    };
  } finally {
    commandsInProgress--;
    lastActivity = Date.now();
  }
  process.stdout.write(JSON.stringify(response) + "\n");
}
await closeSession("end");

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
