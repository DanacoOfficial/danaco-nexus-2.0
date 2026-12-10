// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/cloud-web/src/components/app-frame/app-frame.tsx
// Responsibility:   Implements app-frame.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { ReactNode } from "react";
import type { Quota } from "../../api/types.ts";
import { formatRoute, type Route } from "../../route.ts";
import { QuotaMeter } from "../quota-meter/quota-meter.tsx";
import "./app-frame.css";

/** Interfejs opisuje właściwości układu aplikacji. */
export interface AppFrameProps {
  route: Route;
  quota: Quota | undefined;
  children: ReactNode;
}

const LINKS = [
  { view: "files", label: "Moje pliki", href: formatRoute({ view: "files", path: "/" }) },
  { view: "trash", label: "Kosz", href: formatRoute({ view: "trash" }) },
  { view: "sync", label: "Synchronizacja", href: formatRoute({ view: "sync" }) },
] as const;

/** Komponent układa nawigację widoków, licznik miejsca i treść bieżącego widoku. */
export function AppFrame({ route, quota, children }: AppFrameProps) {
  return (
    <div className="app-frame">
      <aside className="app-frame-side">
        <nav aria-label="Widoki Nexus Cloud">
          <ul className="app-frame-links">
            {LINKS.map((link) => (
              <li key={link.view}>
                <a
                  className="app-frame-link"
                  href={link.href}
                  aria-current={route.view === link.view ? "page" : undefined}
                >
                  {link.label}
                </a>
              </li>
            ))}
          </ul>
        </nav>
        <QuotaMeter quota={quota} />
      </aside>
      <main id="content" className="app-frame-main" tabIndex={-1}>
        {children}
      </main>
    </div>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
