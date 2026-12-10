// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/cloud-web/src/app.tsx
// Responsibility:   Implements app.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useCallback, useEffect, useState } from "react";
import type { CloudApi } from "./api/client.ts";
import type { Quota } from "./api/types.ts";
import { AppFrame } from "./components/app-frame/app-frame.tsx";
import { FileBrowser } from "./components/file-browser/file-browser.tsx";
import { SyncPanel } from "./components/sync-panel/sync-panel.tsx";
import { TrashView } from "./components/trash-view/trash-view.tsx";
import { formatRoute, parseRoute, type Route } from "./route.ts";

/** Interfejs opisuje właściwości aplikacji Nexus Cloud. */
export interface AppProps {
  api: CloudApi;
}

function useRoute(): [Route, (route: Route) => void] {
  const [route, setRoute] = useState(() => parseRoute(window.location.hash));
  useEffect(() => {
    const follow = () => setRoute(parseRoute(window.location.hash));
    window.addEventListener("hashchange", follow);
    return () => window.removeEventListener("hashchange", follow);
  }, []);
  const go = useCallback((next: Route) => {
    window.location.hash = formatRoute(next);
  }, []);
  return [route, go];
}

function useQuota(api: CloudApi): [Quota | undefined, () => void] {
  const [quota, setQuota] = useState<Quota | undefined>(undefined);
  const refresh = useCallback(() => {
    api.quota().then(setQuota, () => setQuota(undefined));
  }, [api]);
  useEffect(refresh, [refresh]);
  return [quota, refresh];
}

/** Komponent wybiera widok według adresu i odświeża licznik miejsca po zmianach plików. */
export function App({ api }: AppProps) {
  const [route, go] = useRoute();
  const [quota, refreshQuota] = useQuota(api);
  const navigate = useCallback((path: string) => go({ view: "files", path }), [go]);
  return (
    <AppFrame route={route} quota={quota}>
      {route.view === "files" && <FileBrowser api={api} path={route.path} onNavigate={navigate} />}
      {route.view === "trash" && <TrashView api={api} onChanged={refreshQuota} />}
      {route.view === "sync" && <SyncPanel api={api} />}
    </AppFrame>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
