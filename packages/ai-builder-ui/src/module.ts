// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/ai-builder-ui/src/module.ts
// Responsibility:   Implements module.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { BUILDER_API_PREFIX } from "./api-url.ts";

export interface ShellModule {
  readonly id: string;
  readonly label: string;
  readonly basePath: string;
  readonly apiPrefix: string;
  readonly requiredScope: string;
}

/** Stała opisuje moduł dla powłoki Nexus Home: nawigację, trasy i zakres tokenu. */
export const builderModule: ShellModule = {
  id: "builder",
  label: "Strony i aplikacje",
  basePath: "/builder",
  apiPrefix: BUILDER_API_PREFIX,
  requiredScope: "nexus.builder",
};

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
