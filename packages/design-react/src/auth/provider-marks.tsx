// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/auth/provider-marks.tsx
// Responsibility:   Implements provider-marks.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { ReactElement } from "react";

export type ExternalProvider = "google" | "microsoft" | "apple" | "github";

/*
 * Kolory znaków Google i Microsoft pochodzą z wytycznych dostawców, nie z tokenów Nexusa;
 * zapis rgb() zostaje poza regułą tokenów kolorów. Znaki Apple i GitHub dziedziczą kolor tekstu.
 */
const GOOGLE_BLUE = "rgb(66 133 244)";
const GOOGLE_GREEN = "rgb(52 168 83)";
const GOOGLE_YELLOW = "rgb(251 188 5)";
const GOOGLE_RED = "rgb(234 67 53)";
const MICROSOFT_RED = "rgb(242 80 34)";
const MICROSOFT_GREEN = "rgb(127 186 0)";
const MICROSOFT_BLUE = "rgb(0 164 239)";
const MICROSOFT_YELLOW = "rgb(255 185 0)";

const APPLE_PATH =
  "M12.152 6.896c-.948 0-2.415-1.078-3.96-1.04-2.04.027-3.91 1.183-4.961 3.014-2.117 3.675-.546 9.103 1.519 12.09 1.013 1.454 2.208 3.09 3.792 3.039 1.52-.065 2.09-.987 3.935-.987 1.831 0 2.35.987 3.96.948 1.637-.026 2.676-1.48 3.676-2.948 1.156-1.688 1.636-3.325 1.662-3.415-.039-.013-3.182-1.221-3.22-4.857-.026-3.04 2.48-4.494 2.597-4.559-1.429-2.09-3.623-2.324-4.39-2.376-2-.156-3.675 1.09-4.61 1.09zM15.53 3.83c.843-1.012 1.4-2.427 1.245-3.83-1.207.052-2.662.805-3.532 1.818-.78.896-1.454 2.338-1.273 3.714 1.338.104 2.715-.688 3.559-1.701";

const GITHUB_PATH =
  "M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61C4.422 18.07 3.633 17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.42.36.81 1.096.81 2.22 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 12.297c0-6.627-5.373-12-12-12";

const MARK_PROPS = {
  viewBox: "0 0 24 24",
  width: 20,
  height: 20,
  "aria-hidden": true,
  focusable: false,
} as const;

export const PROVIDER_LABELS: Readonly<Record<ExternalProvider, string>> = {
  google: "Google",
  microsoft: "Microsoft",
  apple: "Apple",
  github: "GitHub",
};

export const PROVIDER_MARKS: Readonly<Record<ExternalProvider, () => ReactElement>> = {
  google: () => (
    <svg {...MARK_PROPS}>
      <path
        fill={GOOGLE_BLUE}
        d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92a5.06 5.06 0 0 1-2.2 3.32v2.77h3.57c2.08-1.92 3.27-4.74 3.27-8.1z"
      />
      <path
        fill={GOOGLE_GREEN}
        d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"
      />
      <path
        fill={GOOGLE_YELLOW}
        d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"
      />
      <path
        fill={GOOGLE_RED}
        d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"
      />
    </svg>
  ),
  microsoft: () => (
    <svg {...MARK_PROPS}>
      <rect x="2" y="2" width="9.5" height="9.5" fill={MICROSOFT_RED} />
      <rect x="12.5" y="2" width="9.5" height="9.5" fill={MICROSOFT_GREEN} />
      <rect x="2" y="12.5" width="9.5" height="9.5" fill={MICROSOFT_BLUE} />
      <rect x="12.5" y="12.5" width="9.5" height="9.5" fill={MICROSOFT_YELLOW} />
    </svg>
  ),
  apple: () => (
    <svg {...MARK_PROPS}>
      <path fill="currentColor" d={APPLE_PATH} />
    </svg>
  ),
  github: () => (
    <svg {...MARK_PROPS}>
      <path fill="currentColor" d={GITHUB_PATH} />
    </svg>
  ),
};

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
