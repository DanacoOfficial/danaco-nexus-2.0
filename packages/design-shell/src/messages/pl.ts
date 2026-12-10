// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/messages/pl.ts
// Responsibility:   Implements pl.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
/**
 * Jedyne miejsce tekstów powłoki widocznych dla użytkownika. Komponenty React i Lit oraz
 * funkcje z `core` biorą napisy stąd, więc oba warianty mówią tym samym głosem.
 */
export const pl = {
  shell: {
    skipToContent: "Przejdź do treści",
    barLabel: "Nexus",
    switcherButton: "Aplikacje Nexus",
    switcherLoading: "Wczytywanie aplikacji",
    switcherTitle: "Aplikacje Nexus",
    switcherOwn: "Twoje aplikacje",
    switcherPremium: "Nexus Premium",
    premiumEntry: "Nexus Premium",
    premiumEntryHint: "Agent Nexus i usługi dla planów Premium",
    maintenance: "Przerwa techniczna",
    searchLabel: "Szukaj",
    searchPlaceholder: "Szukaj w Nexusie",
    searchOpen: "Otwórz wyszukiwanie",
    searchClose: "Zamknij wyszukiwanie",
    searchOffline: "Wyszukiwanie wymaga połączenia z internetem",
    notifications: "Powiadomienia",
    notificationsUnread: "Powiadomienia, nieprzeczytane: {count}",
    notificationsOffline: "Powiadomienia wymagają połączenia z internetem",
    account: "Konto",
    accountOf: "Konto: {name}",
    offlineBadge: "Bez połączenia",
    agent: "Agent Nexus",
    actions: "Działania aplikacji",
    mainLoadError: "Nie udało się wczytać listy aplikacji. Spróbuj ponownie.",
    retry: "Spróbuj ponownie",
    close: "Zamknij",
  },
  account: {
    profile: "Profil",
    security: "Bezpieczeństwo",
    devices: "Urządzenia",
    help: "Pomoc",
    logout: "Wyloguj",
    logoutOffline: "Wylogowanie wymaga połączenia z internetem",
    logoutFailed: "Nie udało się wylogować. Spróbuj ponownie.",
    theme: "Motyw",
    themeSystem: "Zgodny z systemem",
    themeLight: "Jasny",
    themeDark: "Ciemny",
    themeSaveFailed: "Nie udało się zapisać motywu. Spróbuj ponownie.",
    planFree: "Free",
    planStandard: "Standard",
    planPremium: "Premium",
  },
  banner: {
    dismiss: "Zamknij komunikat",
    premiumAction: "Zobacz plany",
    confirmEmailTitle: "Potwierdź adres e-mail, aby korzystać z tej funkcji.",
    confirmEmailAction: "Potwierdź adres e-mail",
    trialTitle: "Konto próbne nie obejmuje tej funkcji.",
    trialAction: "Załóż bezpłatne konto",
    endedTitle: "Twój plan wygasł. Twoje dane są zachowane.",
    endedAction: "Wznów plan",
    businessTitle: "{usługa} jest w planie Business.",
    businessAction: "Przejdź na Business",
    withoutAiTitle: "{usługa} jest w planach z Agentem Nexus.",
    limitTitle: "Przekroczono limit planu.",
    limitAction: "Przejdź na {plan}",
    limitActionFallback: "Zobacz plany",
    usage: "Wykorzystano {used} z {limit} {unit}",
    usageNoUnit: "Wykorzystano {used} z {limit}",
    upgradeFallbackPlan: "wyższy plan",
  },
  extension: {
    premiumBadge: "Premium",
    more: "Więcej",
    separator: "Nexus Premium",
    resultTitle: "Wynik działania",
    resultRunning: "Agent pracuje nad wynikiem",
    resultDone: "Gotowe",
    resultFailed: "Nie udało się wykonać działania. Spróbuj ponownie.",
    resultClose: "Zamknij panel wyniku",
    dashboardCardTitle: "Agent Nexus",
  },
  plans: {
    free: "Free",
    standard: "Standard",
    premium: "Premium",
    professional: "Professional",
    business: "Business",
  },
  services: {
    agent: "Agent Nexus",
    ai: "Nexus AI",
    memory: "Nexus Memory",
    workspace: "Nexus Workspace",
    builder: "Nexus Builder",
    studio: "Nexus Studio",
    video: "Nexus Video",
    audio: "Nexus Audio",
    agents: "Nexus Agents",
  },
  appNames: {
    home: "Nexus Home",
    agent: "Nexus Agent",
    mail: "Nexus Mail",
    calendar: "Nexus Calendar",
    chat: "Nexus Chat",
    cloud: "Nexus Cloud",
    one: "Nexus One",
  },
} as const;

export type Messages = typeof pl;

/** Podstawia `{nazwa}` wartościami; brakująca wartość zostaje w tekście, żeby błąd był widoczny w testach. */
export function format(
  template: string,
  values: Readonly<Record<string, string | number>>,
): string {
  return template.replace(/\{([^}]+)\}/g, (match, key: string) => {
    const value = values[key];
    return value === undefined ? match : String(value);
  });
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
