// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/app-contract-ts/src/testing/slot-checks-teaser.ts
// Responsibility:   Implements slot-checks-teaser.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { SlotScenario } from "./harness.js";
import { bodyOf, ensure, withTab, type Session, type SlotCheck } from "./check-support.js";
import { eventsPath, premiumOfferUrl, serviceOrigins } from "./slot-spec.js";

const isTeaser = (scenario: SlotScenario) => scenario.declaration.free_behavior === "teaser";

function ownBffOnly(scenario: SlotScenario, session: Session): void {
  const foreign = session.recorder.outside(scenario.appOrigin);
  ensure(foreign.length === 0, `Zaślepka wysłała żądanie poza własny BFF: ${foreign[0]?.url.origin}`);
}

function viewedBodies(session: Session): Record<string, unknown>[] {
  return session.recorder.funnel("viewed").map(bodyOf);
}

export const teaserChecks: SlotCheck[] = [
  {
    name: "Free, teaser: zaślepka z odznaką Premium i aktywnym przyciskiem",
    applies: isTeaser,
    async run(harness, scenario) {
      await withTab(harness, scenario, async (session) => {
        const slot = await session.mount("free");
        ensure(slot.itemCount() >= 1, "Zaślepka nie ma przycisku do wyboru");
        ensure((slot.host.textContent ?? slot.host.shadowRoot?.textContent ?? "").includes("Premium"), "Zaślepka nie ma odznaki Premium");
      });
    },
  },
  {
    name: "Free, teaser: jedno viewed na sesję i wyłącznie własny BFF",
    applies: isTeaser,
    async run(harness, scenario) {
      await withTab(harness, scenario, async (session) => {
        await session.mount("free");
        const requests = session.recorder.funnel();
        ensure(requests.length === 1, `Oczekiwano jednego żądania lejka, jest ${requests.length}`);
        const [request] = requests;
        ensure(request !== undefined && request.method === "POST", "Lejek wymaga POST");
        ensure(request.url.toString() === new URL(eventsPath(scenario.currentApp), scenario.appOrigin).toString(), "Zły adres trasy lejka");
        ensure(request.headers["x-nexus-request"] === "1", "Brak nagłówka X-Nexus-Request: 1");
        ensure(request.credentials === "include", "Żądanie lejka bez credentials: include");
        const body = bodyOf(request);
        ensure(body["extension_id"] === scenario.declaration.id, "Zły extension_id");
        ensure(body["kind"] === "viewed", "Pierwsze zdarzenie nie jest viewed");
        ensure(body["surface"] === scenario.declaration.place.surface, "Zły surface");
        ensure(typeof body["session_id"] === "string" && body["session_id"] !== "", "Brak session_id");
        ownBffOnly(scenario, session);
      });
    },
  },
  {
    name: "Free, teaser: ponowne zamontowanie i drugi egzemplarz w tej samej karcie nie powtarzają viewed",
    applies: isTeaser,
    async run(harness, scenario) {
      await withTab(harness, scenario, async (session) => {
        const first = await session.mount("free");
        const second = await session.mount("free");
        first.unmount();
        await session.mount("free");
        second.unmount();
        ensure(viewedBodies(session).length === 1, `viewed wysłano ${viewedBodies(session).length} razy w jednej karcie`);
      });
    },
  },
  {
    name: "Free, teaser: nowa karta wysyła viewed z innym session_id",
    applies: isTeaser,
    async run(harness, scenario) {
      const sessions: string[] = [];
      for (let tabNumber = 0; tabNumber < 2; tabNumber += 1) {
        await withTab(harness, scenario, async (session) => {
          await session.mount("free");
          const bodies = viewedBodies(session);
          ensure(bodies.length === 1, "Nowa karta nie wysłała dokładnie jednego viewed");
          sessions.push(String(bodies[0]?.["session_id"]));
        });
      }
      ensure(sessions[0] !== sessions[1], "Dwie karty mają ten sam session_id");
    },
  },
  {
    name: "Free, teaser: kliknięcie wysyła activated i przechodzi na ofertę z from",
    applies: isTeaser,
    async run(harness, scenario) {
      await withTab(harness, scenario, async (session) => {
        const slot = await session.mount("free");
        await slot.press(0);
        const activated = session.recorder.funnel("activated");
        ensure(activated.length === 1, `Oczekiwano jednego activated, jest ${activated.length}`);
        const viewed = viewedBodies(session)[0];
        ensure(bodyOf(activated[0]!)["session_id"] === viewed?.["session_id"], "activated ma inny session_id niż viewed");
        ensure(bodyOf(activated[0]!)["extension_id"] === scenario.declaration.id, "activated ma zły extension_id");
        ensure(session.navigations.length === 1, `Oczekiwano jednego przejścia, jest ${session.navigations.length}`);
        ensure(session.navigations[0] === premiumOfferUrl(scenario.contexts.free, scenario.declaration.id), "Zły adres oferty");
        ownBffOnly(scenario, session);
      });
    },
  },
  {
    name: "Free, teaser: błąd lejka nie blokuje przejścia na ofertę",
    applies: isTeaser,
    async run(harness, scenario) {
      for (const failure of ["server-error", "network-error"] as const) {
        await withTab(harness, scenario, async (session) => {
          session.recorder.funnelFailure = failure;
          const slot = await session.mount("free");
          await slot.press(0);
          ensure(session.navigations.length === 1, `Przy błędzie lejka (${failure}) nie nastąpiło przejście na ofertę`);
        });
      }
    },
  },
  {
    name: "Teaser: konto bez usługi punktu, Free z wpisem extensions i Premium z wpisem bez usługi widzą zaślepkę bez żądań do usług Premium",
    applies: isTeaser,
    async run(harness, scenario) {
      for (const key of ["premiumWithoutService", "freeWithExtension", "premiumWithExtensionOnly"] as const) {
        await withTab(harness, scenario, async (session) => {
          const slot = await session.mount(key);
          ensure(slot.itemCount() >= 1, `Kontekst ${key} nie pokazał zaślepki`);
          await slot.press(0);
          const premium = serviceOrigins(scenario.contexts[key]).flatMap((origin) => session.recorder.to(origin));
          ensure(premium.length === 0, `Kontekst ${key} wysłał żądanie do usługi Premium`);
        });
      }
    },
  },
];

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
