// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-docs/.storybook/preview.tsx
// Responsibility:   Implements preview.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { Decorator, Preview } from "@storybook/react-vite";
import { addons } from "storybook/preview-api";
import "@nexus/design-lit";
import "./preview.css";

const THEMES = ["light", "dark", "amoled"] as const;
type ThemeName = (typeof THEMES)[number];

function isTheme(value: unknown): value is ThemeName {
  return THEMES.some((theme) => theme === value);
}

function applyTheme(theme: unknown): void {
  document.documentElement.dataset["theme"] = isTheme(theme) ? theme : "light";
}

interface GlobalsPayload {
  globals: Record<string, unknown>;
}

/** Strony MDX nie uruchamiają dekoratorów historii, więc motyw śledzi zdarzenia globalnych ustawień. */
for (const event of ["setGlobals", "globalsUpdated"]) {
  addons.getChannel().on(event, (payload: GlobalsPayload) => {
    applyTheme(payload.globals["theme"]);
  });
}

const withTheme: Decorator = (Story, context) => {
  applyTheme(context.globals["theme"]);
  return <Story />;
};

const preview: Preview = {
  decorators: [withTheme],
  globalTypes: {
    theme: {
      description: "Motyw interfejsu",
      toolbar: {
        title: "Motyw",
        icon: "paintbrush",
        dynamicTitle: true,
        items: [
          { value: "light", title: "Jasny" },
          { value: "dark", title: "Ciemny" },
          { value: "amoled", title: "AMOLED" },
        ],
      },
    },
  },
  initialGlobals: { theme: "light" },
  parameters: { layout: "padded", controls: { expanded: true } },
};

export default preview;

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
