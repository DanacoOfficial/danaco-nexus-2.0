// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/app-contract-ts/src/testing/harness.ts
// Responsibility:   Implements harness.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { SlotDeclaration, SlotShellContext } from "./slot-spec.js";

export interface TabEnvironment {
  /** Zastępuje `fetch` karty; komponent nie może używać innego kanału sieciowego. */
  fetch: typeof fetch;
  /** Funkcja jest wywoływana zamiast przejścia przeglądarki na nowy adres (przejście na ofertę). */
  navigate: (url: string) => void;
}

export interface SlotMountOptions {
  declaration: SlotDeclaration;
  context: SlotShellContext;
  /** Identyfikator aplikacji gospodarza; BFF aplikacji leży pod `appOrigin`. */
  currentApp: string;
  appOrigin: string;
  contextType: string;
  contextId: string;
}

export interface MountedSlot {
  /** Element, który aplikacja umieszcza w stronie: kontener Reacta albo `nx-extension-slot`. */
  host: Element;
  /** Liczba przycisków i pozycji, które użytkownik może wybrać. */
  itemCount(): number;
  /** Wybiera pozycję (kliknięcie) i czeka, aż komponent skończy obsługę. */
  press(index: number): Promise<void>;
  unmount(): void;
}

/** Jedna karta przeglądarki: własny `sessionStorage`, stały `session_id` lejka. */
export interface SlotTab {
  /** Dokument karty, w którym nasłuchuje test (zdarzenia komponentu przechodzą do dokumentu). */
  document: Document;
  mount(options: SlotMountOptions): Promise<MountedSlot>;
  close(): void;
}

/** Adapter implementacji slotu (React albo Lit z galerii `nexus-design`); zestaw testów zna tylko ten interfejs. */
export interface SlotHarness {
  name: string;
  openTab(environment: TabEnvironment): Promise<SlotTab>;
}

export interface SlotScenario {
  name: string;
  declaration: SlotDeclaration;
  currentApp: string;
  appOrigin: string;
  contexts: {
    free: SlotShellContext;
    premium: SlotShellContext;
    premiumWithoutService: SlotShellContext;
    /** Pole zawiera konto Free z wpisem `extensions` (stan niedozwolony schematem, obrona w głąb). */
    freeWithExtension: SlotShellContext;
    /** Pole zawiera konto Premium z wpisem `extensions`, ale bez usługi punktu w `services` (stan niedozwolony
    /** schematem, obrona w głąb). */
    premiumWithExtensionOnly: SlotShellContext;
  };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
