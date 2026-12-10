// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/cloud-web/src/components/path-bar/path-bar.tsx
// Responsibility:   Implements path-bar.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { crumbsOf } from "../../format.ts";
import "./path-bar.css";

/** Interfejs opisuje właściwości paska ścieżki. */
export interface PathBarProps {
  path: string;
  onNavigate: (path: string) => void;
}

/** Komponent pokazuje ścieżkę bieżącego folderu jako nawigację okruszkową. */
export function PathBar({ path, onNavigate }: PathBarProps) {
  const crumbs = crumbsOf(path);
  return (
    <nav className="path-bar" aria-label="Ścieżka folderu">
      <ol className="path-bar-list">
        {crumbs.map((crumb, index) => {
          const last = index === crumbs.length - 1;
          return (
            <li key={crumb.path} className="path-bar-item">
              {last ? (
                <span className="path-bar-current" aria-current="page">
                  {crumb.name}
                </span>
              ) : (
                <button
                  type="button"
                  className="path-bar-link"
                  onClick={() => {
                    onNavigate(crumb.path);
                  }}
                >
                  {crumb.name}
                </button>
              )}
            </li>
          );
        })}
      </ol>
    </nav>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
