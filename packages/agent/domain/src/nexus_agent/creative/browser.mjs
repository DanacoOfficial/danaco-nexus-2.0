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
// NODE_PATH, więc ścieżkę podaje serwer (NEXUS_PLAYWRIGHT) i importujemy ją wprost. Bez niej:
// moduły globalne tego Node'a (<node>/lib/node_modules), w każdym układzie /danaco/programy.
const PLAYWRIGHT =
  process.env.NEXUS_PLAYWRIGHT ||
  path.join(path.dirname(process.execPath), "..", "lib", "node_modules", "playwright");
const { chromium } = await import(pathToFileURL(path.join(PLAYWRIGHT, "index.mjs")).href);

const SZEROKOSCI = { telefon: [390, 844], tablet: [820, 1180], komputer: [1440, 900] };
const LIMIT_TEKSTU = 12000;
const LIMIT_ELEMENTOW = 60;
// Pod obciążeniem (testy równoległe, zajęty host) start Chromium i ładowanie strony trwają dłużej:
// limit można podnieść zmienną NEXUS_CZAS_AKCJI_MS; domyślnie 20 s.
const CZAS_AKCJI_MS = Number(process.env.NEXUS_CZAS_AKCJI_MS) > 0 ? Number(process.env.NEXUS_CZAS_AKCJI_MS) : 20000;

// Podgląd na żywo: ta sama karta, którą steruje agent, jest widoczna dla użytkownika przez sesję
// CDP (Playwright newCDPSession — rura, bez otwartego portu debugowania). Gniazdo uniksowe
// konta (NEXUS_GNIAZDO_NA_ZYWO) jest jednocześnie rejestrem sesji: zajęte = na koncie działa już
// przeglądarka. Ruch przeglądarki idzie przez pośrednika sieci (NEXUS_PROXY_URL).
const GNIAZDO = process.env.NEXUS_GNIAZDO_NA_ZYWO || "";
const PROXY = process.env.NEXUS_PROXY_URL || "";
const BEZCZYNNOSC_MS = Number(process.env.NEXUS_BEZCZYNNOSC_MS) || 10 * 60 * 1000;
const KROK_BEZCZYNNOSCI_MS = Number(process.env.NEXUS_BEZCZYNNOSC_KROK_MS) || 15000;
const CZEKANIE_NA_ODDANIE_MS = Number(process.env.NEXUS_CZEKANIE_NA_ODDANIE_MS) || 30000;

/** Metody CDP dostępne dla klienta podglądu; reszta jest odrzucana. */
const METODY_CDP = new Set([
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
const ZDARZENIA_CDP = [
  "Page.screencastFrame", "Page.frameNavigated", "Runtime.consoleAPICalled", "Runtime.exceptionThrown",
  "Network.requestWillBeSent", "Network.responseReceived", "Network.loadingFinished", "Network.loadingFailed",
  "Overlay.inspectNodeRequested",
];

let przegladarka = null;
let kontekst = null;
let karta = null;
let cdp = null;
let serwerNaZywo = null;
const klienci = new Set();
let sterowanie = "agent"; // agent | uzytkownik
let czekajacyNaOddanie = [];
let ostatniaAktywnosc = Date.now();
let wygasla = false;
let polecenWToku = 0; // polecenia agenta w trakcie: sesja z pracującym agentem nie jest bezczynna
let zegarBezczynnosci = null;

/** Błąd, którego treść ma trafić do agenta bez przeróbek. */
class BladDlaAgenta extends Error {}

function ustawSterowanie(stan) {
  sterowanie = stan;
  rozglos({ zd: "@sterowanie", p: { stan } });
  if (stan === "agent") {
    const czekajacy = czekajacyNaOddanie;
    czekajacyNaOddanie = [];
    for (const wznow of czekajacy) wznow();
  }
}

/** Agent czeka, gdy użytkownik ma sterowanie; po limicie dostaje jasną informację. */
async function czekajNaSterowanie() {
  if (sterowanie === "agent") return;
  await new Promise((wznow) => {
    czekajacyNaOddanie.push(wznow);
    setTimeout(wznow, CZEKANIE_NA_ODDANIE_MS).unref?.();
  });
  if (sterowanie !== "agent") {
    throw new BladDlaAgenta(
      "Użytkownik przejął sterowanie przeglądarką i jeszcze go nie oddał. Poczekaj chwilę i ponów działanie albo poproś użytkownika o dokończenie czynności.",
    );
  }
}

function rozglos(wiadomosc) {
  const wiersz = JSON.stringify(wiadomosc) + "\n";
  for (const klient of klienci) if (!klient.destroyed) klient.write(wiersz);
}

function zywe(sciezka) {
  return new Promise((wynik) => {
    const proba = net.connect(sciezka);
    proba.once("connect", () => { proba.destroy(); wynik(true); });
    proba.once("error", () => wynik(false));
  });
}

async function zajmijGniazdo() {
  if (!GNIAZDO || serwerNaZywo) return;
  const zajete = new BladDlaAgenta(
    "Na tym koncie działa już sesja przeglądarki (jedna sesja na konto). Zamknij ją albo poczekaj, aż wygaśnie po 10 minutach bezczynności.",
  );
  if (fs.existsSync(GNIAZDO)) {
    if (await zywe(GNIAZDO)) throw zajete;
    fs.rmSync(GNIAZDO, { force: true });
  }
  const serwer = net.createServer(obsluzKlienta);
  await new Promise((ok, blad) => {
    serwer.once("error", (e) => blad(e.code === "EADDRINUSE" ? zajete : e));
    serwer.listen(GNIAZDO, ok);
  });
  fs.chmodSync(GNIAZDO, 0o600);
  serwerNaZywo = serwer;
}

async function zwolnijGniazdo() {
  const serwer = serwerNaZywo;
  serwerNaZywo = null;
  for (const klient of klienci) klient.destroy();
  klienci.clear();
  if (!serwer) return; // gniazdo należy do innej sesji tego konta — nie ruszamy
  await new Promise((ok) => serwer.close(ok));
  fs.rmSync(GNIAZDO, { force: true });
}

async function zamknijSesje(powod) {
  rozglos({ zd: "@zamknieto", p: { powod } });
  const okno = przegladarka;
  przegladarka = kontekst = karta = cdp = null;
  ustawSterowanie("agent");
  if (zegarBezczynnosci) clearInterval(zegarBezczynnosci);
  zegarBezczynnosci = null;
  await zwolnijGniazdo();
  await okno?.close().catch(() => {});
}

function pilnujBezczynnosci() {
  ostatniaAktywnosc = Date.now();
  zegarBezczynnosci = setInterval(() => {
    if (!polecenWToku && Date.now() - ostatniaAktywnosc > BEZCZYNNOSC_MS) {
      wygasla = true;
      void zamknijSesje("bezczynnosc");
    }
  }, KROK_BEZCZYNNOSCI_MS);
  zegarBezczynnosci.unref?.();
}

function posprzatajPoKliencie() {
  if (klienci.size || !cdp) return;
  for (const metoda of ["Page.stopScreencast", "Overlay.setInspectMode", "Overlay.disable", "Network.disable", "Runtime.disable", "DOM.disable", "CSS.disable"]) {
    cdp.send(metoda, metoda === "Overlay.setInspectMode" ? { mode: "none", highlightConfig: {} } : {}).catch(() => {});
  }
  // Nikt nie ogląda — sterowanie wraca do agenta, żeby jego narzędzia nie czekały w nieskończoność.
  if (sterowanie !== "agent") ustawSterowanie("agent");
}

function obsluzKlienta(gniazdo) {
  klienci.add(gniazdo);
  gniazdo.setEncoding("utf8");
  gniazdo.on("error", () => {});
  gniazdo.on("close", () => { klienci.delete(gniazdo); posprzatajPoKliencie(); });
  const wiersze = readline.createInterface({ input: gniazdo });
  wiersze.on("line", async (wiersz) => {
    let zadanie;
    try { zadanie = JSON.parse(wiersz); } catch { return; }
    const odpowiedz = { id: zadanie.id };
    try {
      odpowiedz.wynik = await polecenieKlienta(gniazdo, zadanie);
    } catch (blad) {
      odpowiedz.blad = String(blad?.message || blad).slice(0, 400);
    }
    if (!gniazdo.destroyed) gniazdo.write(JSON.stringify(odpowiedz) + "\n");
  });
}

async function polecenieKlienta(gniazdo, { m, p }) {
  switch (m) {
    case "@stan":
      return { sterowanie, adres: karta?.url() ?? "", tytul: karta ? await karta.title() : "" };
    case "@sterowanie":
      ostatniaAktywnosc = Date.now();
      ustawSterowanie(p?.stan === "uzytkownik" ? "uzytkownik" : "agent");
      return { sterowanie };
    case "@aktywnosc":
      ostatniaAktywnosc = Date.now();
      return {};
    case "@zamknij":
      setImmediate(() => zamknijSesje("uzytkownik"));
      return {};
    default:
      break;
  }
  if (!cdp) throw new Error("Sesja przeglądarki jest zamknięta.");
  if (!METODY_CDP.has(m)) throw new Error(`Metoda ${m} jest niedostępna.`);
  if (m.startsWith("Input.")) ostatniaAktywnosc = Date.now();
  return cdp.send(m, p ?? {});
}

function przekazZdarzenie(nazwa, p) {
  if (nazwa === "Page.screencastFrame") {
    // Wolny odbiorca: klatkę gubimy tu, ale potwierdzamy ją, żeby Chromium nie wstrzymał strumienia.
    if ([...klienci].some((k) => k.writableNeedDrain)) {
      cdp?.send("Page.screencastFrameAck", { sessionId: p.sessionId }).catch(() => {});
      return;
    }
  }
  rozglos({ zd: nazwa, p });
}

async function zapewnijKarte(urzadzenie = "komputer") {
  if (karta) return karta;
  await zajmijGniazdo();
  try {
    przegladarka = await chromium.launch({
      // Pośrednik obejmuje tylko TCP: WebRTC nie może wysyłać UDP (STUN) z pominięciem pośrednika.
      args: ["--no-sandbox", "--force-webrtc-ip-handling-policy=disable_non_proxied_udp"],
      // Cały ruch przez pośrednika sieci z kontrolą adresu; <-loopback> zabiera domyślne
      // omijanie pośrednika dla localhost i 127.0.0.1, więc adresy własne serwera też są odrzucane.
      ...(PROXY ? { proxy: { server: PROXY, bypass: "<-loopback>" } } : {}),
    });
  } catch (blad) {
    await zwolnijGniazdo();
    throw blad;
  }
  const [szerokosc, wysokosc] = SZEROKOSCI[urzadzenie] ?? SZEROKOSCI.komputer;
  kontekst = await przegladarka.newContext({
    viewport: { width: szerokosc, height: wysokosc },
    locale: "pl-PL",
    // Bez uprawnień do kamery, mikrofonu i położenia — agent ich nie potrzebuje.
    permissions: [],
  });
  kontekst.setDefaultTimeout(CZAS_AKCJI_MS);
  karta = await kontekst.newPage();
  cdp = await kontekst.newCDPSession(karta);
  for (const nazwa of ZDARZENIA_CDP) cdp.on(nazwa, (p) => przekazZdarzenie(nazwa, p));
  wygasla = false;
  pilnujBezczynnosci();
  return karta;
}

/** Elementy, w które da się kliknąć albo coś wpisać — to jest mapa strony dla modelu. */
async function elementy() {
  return karta.evaluate((limit) => {
    const widoczny = (el) => {
      const r = el.getBoundingClientRect();
      return r.width > 2 && r.height > 2 && getComputedStyle(el).visibility !== "hidden";
    };
    const nazwa = (el) =>
      (el.getAttribute("aria-label") || el.innerText || el.value || el.getAttribute("placeholder") || el.getAttribute("title") || "")
        .replace(/\s+/g, " ")
        .trim()
        .slice(0, 80);
    const wynik = [];
    for (const el of document.querySelectorAll("a[href], button, input, select, textarea, [role=button], [role=link], [role=tab]")) {
      if (!widoczny(el) || wynik.length >= limit) continue;
      const rodzaj = el.tagName === "A" ? "odsyłacz" : el.tagName === "INPUT" || el.tagName === "TEXTAREA" ? "pole" : el.tagName === "SELECT" ? "lista" : "przycisk";
      const pozycja = { rodzaj, nazwa: nazwa(el) };
      if (el.tagName === "A" && el.href) pozycja.adres = el.href.slice(0, 200);
      if (el.tagName === "INPUT") pozycja.typ = el.type;
      if (pozycja.nazwa) wynik.push(pozycja);
    }
    return wynik;
  }, LIMIT_ELEMENTOW);
}

async function stan(zrzutDo) {
  const tekst = await karta.evaluate((limit) => {
    const korzen = document.querySelector("main") || document.body;
    return (korzen.innerText || "").replace(/\n{3,}/g, "\n\n").slice(0, limit);
  }, LIMIT_TEKSTU);
  const odpowiedz = {
    ok: true,
    adres: karta.url(),
    tytul: await karta.title(),
    tekst,
    elementy: await elementy(),
  };
  if (zrzutDo) {
    await karta.screenshot({ path: zrzutDo, fullPage: false });
    odpowiedz.zrzut = zrzutDo;
  }
  return odpowiedz;
}

/** Element wskazany opisem: najpierw rola i nazwa dostępna, potem widoczny tekst, na końcu selektor CSS. */
function wskaz(opis) {
  if (opis.startsWith("css=")) return karta.locator(opis.slice(4)).first();
  return karta
    .getByRole("button", { name: opis, exact: false })
    .or(karta.getByRole("link", { name: opis, exact: false }))
    .or(karta.getByLabel(opis, { exact: false }))
    .or(karta.getByPlaceholder(opis, { exact: false }))
    .or(karta.getByText(opis, { exact: false }))
    .first();
}

async function wykonaj(polecenie) {
  if (polecenie.akcja !== "zamknij") {
    ostatniaAktywnosc = Date.now();
    rozglos({ zd: "@agent", p: {} }); // podgląd wie, że agent pracuje (bezczynność liczy też jego polecenia)
    await czekajNaSterowanie();
    if (polecenie.akcja !== "otworz" && !karta) {
      throw new BladDlaAgenta(
        wygasla
          ? "Sesja przeglądarki wygasła po 10 minutach bezczynności. Otwórz stronę ponownie (browser_open)."
          : "Przeglądarka nie jest otwarta. Najpierw otwórz stronę (browser_open).",
      );
    }
  }
  switch (polecenie.akcja) {
    case "otworz": {
      await zapewnijKarte(polecenie.urzadzenie);
      await karta.goto(polecenie.adres, { waitUntil: "domcontentloaded", timeout: CZAS_AKCJI_MS });
      await karta.waitForLoadState("networkidle", { timeout: 8000 }).catch(() => {});
      return stan(polecenie.zrzut);
    }
    case "klik":
      await wskaz(polecenie.co).click({ timeout: CZAS_AKCJI_MS });
      await karta.waitForLoadState("networkidle", { timeout: 8000 }).catch(() => {});
      return stan(polecenie.zrzut);
    case "wpisz":
      await wskaz(polecenie.pole).fill(polecenie.tekst, { timeout: CZAS_AKCJI_MS });
      if (polecenie.zatwierdz) {
        await karta.keyboard.press("Enter");
        await karta.waitForLoadState("networkidle", { timeout: 8000 }).catch(() => {});
      }
      return stan(polecenie.zrzut);
    case "przewin":
      await karta.evaluate((ile) => window.scrollBy(0, ile), polecenie.ile ?? 800);
      return stan(polecenie.zrzut);
    case "wstecz":
      await karta.goBack({ timeout: CZAS_AKCJI_MS });
      return stan(polecenie.zrzut);
    case "stan":
      return stan(polecenie.zrzut);
    case "zamknij":
      await zamknijSesje("agent");
      return { ok: true, zamkniete: true };
    default:
      return { ok: false, blad: `Nieznana akcja: ${polecenie.akcja}` };
  }
}

/** Nieudane wskazanie elementu bez listy tego, co na stronie jest, skazuje model na zgadywanie. */
async function podpowiedz() {
  if (!karta) return "";
  try {
    const nazwy = (await elementy()).map((e) => `${e.rodzaj} „${e.nazwa}”`).slice(0, 25);
    return nazwy.length ? ` Na stronie są: ${nazwy.join(", ")}.` : "";
  } catch {
    return "";
  }
}

const wejscie = readline.createInterface({ input: process.stdin });
for await (const wiersz of wejscie) {
  if (!wiersz.trim()) continue;
  let odpowiedz;
  polecenWToku++;
  try {
    odpowiedz = await wykonaj(JSON.parse(wiersz));
  } catch (blad) {
    const tresc = String(blad?.message || blad);
    const brakElementu = !(blad instanceof BladDlaAgenta) && /Timeout|strict mode|resolved to 0/.test(tresc);
    odpowiedz = {
      ok: false,
      blad: (brakElementu ? "Nie znalazłem takiego elementu na stronie." : tresc.slice(0, 400)) +
        (brakElementu ? await podpowiedz() : ""),
    };
  } finally {
    polecenWToku--;
    ostatniaAktywnosc = Date.now();
  }
  process.stdout.write(JSON.stringify(odpowiedz) + "\n");
}
await zamknijSesje("koniec");
