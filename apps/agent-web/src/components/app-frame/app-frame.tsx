// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/agent-web/src/components/app-frame/app-frame.tsx
// Responsibility:   Implements app-frame.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { ReactNode } from "react";
import "./app-frame.css";

/** Interfejs opisuje właściwości układu aplikacji agenta. */
export interface AppFrameProps {
  /** Pole mówi, który obszar widać na wąskim ekranie: lista rozmów albo treść. */
  focus: "list" | "content";
  banner: ReactNode;
  list: ReactNode;
  children: ReactNode;
}

/** Komponent układa listę rozmów obok treści; na ekranie węższym niż 48rem pokazuje jeden obszar naraz. */
export function AppFrame({ focus, banner, list, children }: AppFrameProps) {
  return (
    <div className="app-frame" data-focus={focus}>
      {banner}
      <div className="app-frame-body">
        <nav className="app-frame-list" aria-label="Lista rozmów">
          {list}
        </nav>
        <main id="content" className="app-frame-main" tabIndex={-1}>
          {children}
        </main>
      </div>
    </div>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
