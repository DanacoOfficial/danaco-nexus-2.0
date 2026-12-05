// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-docs/stories/token-swatches.tsx
// Responsibility:   Implements token-swatches.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import tokens from "@nexus/design-tokens/json/tokens.resolved.json" with { type: "json" };

interface TokenSwatchesProps {
  /** Początek nazwy zmiennej, na przykład `--nx-color-primary`; puste wybiera role motywu. */
  prefix?: string;
}

const ROLE_NAMES = Object.keys(tokens.themes.light).filter(
  (name) => !name.includes("elevation") && !name.includes("effect"),
);

/** Próbki kolorów z żywych zmiennych `--nx-*`: zmieniają się razem z motywem wybranym na pasku Storybook. */
export function TokenSwatches({ prefix = "" }: TokenSwatchesProps) {
  const names = prefix
    ? Object.keys(tokens.core).filter((name) => name.startsWith(prefix))
    : ROLE_NAMES;
  return (
    <ul
      style={{
        display: "grid",
        gridTemplateColumns: "repeat(auto-fill, minmax(16rem, 1fr))",
        gap: "var(--nx-space-3)",
        padding: 0,
        listStyle: "none",
      }}
    >
      {names.map((name) => (
        <li
          key={name}
          style={{ display: "flex", gap: "var(--nx-space-2)", alignItems: "center", minWidth: 0 }}
        >
          <span
            aria-hidden="true"
            style={{
              width: "2rem",
              height: "2rem",
              flex: "none",
              borderRadius: "var(--nx-radius-md)",
              border: "1px solid var(--nx-line-strong)",
              background: `var(${name})`,
            }}
          />
          <code style={{ overflowWrap: "anywhere" }}>{name}</code>
        </li>
      ))}
    </ul>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
