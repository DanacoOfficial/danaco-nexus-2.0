// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/auth/external-provider-buttons.tsx
// Responsibility:   Implements external-provider-buttons.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { cx, type BaseProps } from "../types.ts";
import { PROVIDER_LABELS, PROVIDER_MARKS, type ExternalProvider } from "./provider-marks.tsx";

export type { ExternalProvider } from "./provider-marks.tsx";

export interface ExternalProviderButtonsProps extends BaseProps {
  /** Włączeni dostawcy z `GET /api/identity/v1/external/providers`; pusta lista nie rysuje nic. */
  providers: readonly ExternalProvider[];
  /** Funkcja zwraca adres startu przepływu dostawcy (`…/external/{provider}/start`) wraz z identyfikatorem
  /** interakcji. */
  hrefFor: (provider: ExternalProvider) => string;
  /** Pole przyjmuje `continue` w logowaniu i `signup` w rejestracji. */
  intent?: "continue" | "signup";
}

const VERBS = {
  continue: "Kontynuuj z",
  signup: "Załóż konto przez",
} as const;

/** Przyciski logowania przez dostawców zewnętrznych; każdy jest odsyłaczem rozpoczynającym przepływ OIDC. */
export function ExternalProviderButtons({
  providers,
  hrefFor,
  intent = "continue",
  className,
  ...rest
}: ExternalProviderButtonsProps) {
  if (providers.length === 0) return null;
  return (
    <ul className={cx("nx-providers", className)} aria-label="Inne sposoby logowania" {...rest}>
      {providers.map((provider) => {
        const Mark = PROVIDER_MARKS[provider];
        return (
          <li key={provider}>
            <a
              className="nx-button nx-focusable nx-pressable nx-transition"
              data-variant="secondary"
              data-size="lg"
              data-full-width=""
              href={hrefFor(provider)}
            >
              <Mark />
              <span>{`${VERBS[intent]} ${PROVIDER_LABELS[provider]}`}</span>
            </a>
          </li>
        );
      })}
    </ul>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
