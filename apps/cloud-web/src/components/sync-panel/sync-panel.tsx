// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/cloud-web/src/components/sync-panel/sync-panel.tsx
// Responsibility:   Implements sync-panel.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useEffect, useState } from "react";
import { EmptyState, Skeleton } from "@nexus/design-react";
import type { CloudApi } from "../../api/client.ts";
import { messageOf } from "../../api/problem.ts";
import type { SyncInfo } from "../../api/types.ts";
import "./sync-panel.css";

/** Interfejs opisuje właściwości panelu synchronizacji. */
export interface SyncPanelProps {
  api: CloudApi;
}

const APP_LABELS: Readonly<Record<string, string>> = {
  desktop: "Aplikacja na komputer (Windows, macOS, Linux)",
  android: "Aplikacja na Androida",
  ios: "Aplikacja na iPhone'a i iPada",
};

/** Komponent pokazuje dane konfiguracji aplikacji synchronizacji i odnośniki do ich pobrania. */
export function SyncPanel({ api }: SyncPanelProps) {
  const [info, setInfo] = useState<SyncInfo | undefined>(undefined);
  const [error, setError] = useState<string | undefined>(undefined);

  useEffect(() => {
    let active = true;
    api.syncInfo().then(
      (found) => {
        if (active) setInfo(found);
      },
      (failure: unknown) => {
        if (active) setError(messageOf(failure));
      },
    );
    return () => {
      active = false;
    };
  }, [api]);

  if (error !== undefined) {
    return <EmptyState variant="error" title="Nie wczytano danych synchronizacji" description={error} headingLevel={2} />;
  }
  return (
    <section className="sync-panel" aria-labelledby="sync-panel-title">
      <h1 id="sync-panel-title" className="sync-panel-title">Synchronizacja</h1>
      <p className="sync-panel-lead">
        Zainstaluj aplikację Nextcloud i zaloguj się kontem Nexus. Aplikacja poprosi o adres serwera podany niżej.
      </p>
      {info === undefined ? (
        <Skeleton />
      ) : (
        <>
          <dl className="sync-panel-data">
            <dt>Adres serwera</dt>
            <dd>{info.server_url}</dd>
            <dt>Adres WebDAV</dt>
            <dd>{info.webdav_url}</dd>
            <dt>Login</dt>
            <dd>{info.uid}</dd>
          </dl>
          <ul className="sync-panel-apps">
            {Object.entries(info.apps).map(([key, url]) => (
              <li key={key}>
                <a className="sync-panel-link" href={url} target="_blank" rel="noopener noreferrer">
                  {APP_LABELS[key] ?? key}
                </a>
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
