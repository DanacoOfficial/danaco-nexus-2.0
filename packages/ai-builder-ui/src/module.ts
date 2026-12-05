// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import { BUILDER_API_PREFIX } from "./api-url.ts";

export interface ShellModule {
  readonly id: string;
  readonly label: string;
  readonly basePath: string;
  readonly apiPrefix: string;
  readonly requiredScope: string;
}

/** Opis modułu dla powłoki Nexus Home: nawigacja, trasy i zakres tokenu. */
export const builderModule: ShellModule = {
  id: "builder",
  label: "Strony i aplikacje",
  basePath: "/builder",
  apiPrefix: BUILDER_API_PREFIX,
  requiredScope: "nexus.builder",
};
