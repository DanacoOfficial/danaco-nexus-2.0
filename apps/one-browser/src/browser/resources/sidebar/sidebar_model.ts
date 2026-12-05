// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/one-browser/src/browser/resources/sidebar/sidebar_model.ts
// Responsibility:   Implements sidebar_model.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// Nexus One — typy i stałe panelu bocznego Nexus (ADR-0038): sekcje, klucze preferencji, kody błędów.

export type Section = 'history'|'cloud'|'notes'|'collections';

// Słownik mapuje kod błędu z przeglądarki albo usługi na klucz napisu (loadTimeData).
export const ERRORS: Record<string, string> = {
  not_signed_in: 'errorNotSignedIn',
  network: 'errorNetwork',
  no_page: 'errorNoPage',
  too_large: 'errorTooLarge',
  quota_exceeded: 'errorQuota',
  file_too_large: 'errorTooLarge',
  name_taken: 'errorNameTaken',
  wrong_passphrase: 'errorWrongPassphrase',
  passphrase_too_short: 'errorPassphraseTooShort',
  busy: 'errorBusy',
  invalid_backup: 'errorInvalidBackup',
  not_found: 'errorNotFound',
  file_infected: 'errorInfected',
  scan_unavailable: 'errorScanUnavailable',
};

// Ostatnio otwarta sekcja jest preferencją urządzenia (localStorage profilu), nie synchronizowanym ustawieniem.
export const SECTION_KEY = 'nexus.sidebar.section';

export const PAGE_SECTIONS: Record<string, Section> = {
  'cloud': 'cloud',
  'collections': 'collections',
};

export interface FolderCrumb {
  id: string|null;
  name: string;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
