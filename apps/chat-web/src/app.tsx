// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/app.tsx
// Responsibility:   Implements app.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { EmptyState } from "@nexus/design-react";
import type { ChatApi } from "./api/client.ts";
import type { Conversation, LookupResult } from "./api/types.ts";
import { AppFrame } from "./components/app-frame/app-frame.tsx";
import { ConnectionBanner } from "./components/connection-banner/connection-banner.tsx";
import { InboxPanel } from "./components/inbox-panel/inbox-panel.tsx";
import { NewConversationDialog } from "./components/new-conversation-dialog/new-conversation-dialog.tsx";
import { SettingsView } from "./components/settings-view/settings-view.tsx";
import { ThreadView } from "./components/thread-view/thread-view.tsx";
import { useLiveStatus } from "./live/use-live.ts";
import { parseRoute, routeHash, type Route } from "./route.ts";
import { useInbox, type Inbox } from "./state/use-inbox.ts";

/** Interfejs opisuje właściwości aplikacji Nexus Chat. */
export interface AppProps {
  api: ChatApi;
}

function useRoute(): Route {
  const [route, setRoute] = useState(() => parseRoute(window.location.hash));
  useEffect(() => {
    const follow = () => setRoute(parseRoute(window.location.hash));
    window.addEventListener("hashchange", follow);
    return () => window.removeEventListener("hashchange", follow);
  }, []);
  return route;
}

function go(route: Route): void {
  window.location.hash = routeHash(route);
}

function useAccount(api: ChatApi) {
  const [me, setMe] = useState<string | undefined>(undefined);
  const [names, setNames] = useState<ReadonlyMap<string, string>>(new Map());
  useEffect(() => {
    api.me().then(
      (account) => {
        setMe(account.sub);
        setNames((previous) => new Map(previous).set(account.sub, account.name));
      },
      () => undefined,
    );
  }, [api]);
  const addPeople = useCallback((people: readonly LookupResult[]) => {
    setNames((previous) => {
      const next = new Map(previous);
      for (const person of people) next.set(person.sub, person.display_name);
      return next;
    });
  }, []);
  return { me, names, addPeople };
}

const PEOPLE_BATCH = 100;

function usePeople(api: ChatApi, items: readonly Conversation[], names: ReadonlyMap<string, string>, addPeople: (people: readonly LookupResult[]) => void) {
  const requested = useRef(new Set<string>());
  useEffect(() => {
    const unknown = [...new Set(items.flatMap((item) => item.member_ids))].filter((sub) => !names.has(sub) && !requested.current.has(sub));
    for (let start = 0; start < unknown.length; start += PEOPLE_BATCH) {
      const batch = unknown.slice(start, start + PEOPLE_BATCH);
      for (const sub of batch) requested.current.add(sub);
      api.people(batch).then(addPeople, () => undefined);
    }
  }, [api, items, names, addPeople]);
}

function useOpenConversation(inbox: Inbox, id: string | undefined): Conversation | undefined {
  const found = id === undefined ? undefined : inbox.items.find((item) => item.id === id);
  const { refresh, state } = inbox;
  useEffect(() => {
    if (id !== undefined && found === undefined && state === "ready") void refresh(id);
  }, [id, found, state, refresh]);
  return found;
}

/** Komponent wybiera widok według adresu i łączy listę rozmów z widokiem rozmowy i ustawieniami. */
export function App({ api }: AppProps) {
  const route = useRoute();
  const status = useLiveStatus();
  const { me, names, addPeople } = useAccount(api);
  const activeId = route.view === "conversation" ? route.id : undefined;
  const inbox = useInbox(api, me, activeId);
  usePeople(api, inbox.items, names, addPeople);
  const open = useOpenConversation(inbox, activeId);
  const [creating, setCreating] = useState(false);
  const { dispatch } = inbox;
  const effects = useMemo(
    () => ({
      onConversation: (conversation: Conversation) => dispatch({ type: "upsert", conversation }),
      onRemoved: (id: string) => {
        dispatch({ type: "remove", id });
        go({ view: "inbox" });
      },
    }),
    [dispatch],
  );
  const onRead = useCallback((seq: number) => {
    if (activeId !== undefined) dispatch({ type: "read", conversationId: activeId, seq });
  }, [activeId, dispatch]);
  const created = (conversation: Conversation, people: LookupResult[]) => {
    addPeople(people);
    dispatch({ type: "upsert", conversation });
    setCreating(false);
    go({ view: "conversation", id: conversation.id, seq: undefined });
  };
  let content;
  if (route.view === "settings") content = <SettingsView api={api} me={me} names={names} />;
  else if (open !== undefined) {
    content = <ThreadView key={open.id} api={api} conversation={open} me={me} names={names} onRead={onRead} onPeople={addPeople} {...effects} />;
  } else {
    const missing = activeId !== undefined && inbox.state === "ready";
    content = (
      <EmptyState
        variant={missing ? "no-results" : "empty"}
        headingLevel={2}
        title={missing ? "Nie znaleziono rozmowy" : "Wybierz rozmowę"}
        description={missing ? "Rozmowa została ukryta, zamknięta albo nie masz do niej dostępu." : "Wybierz rozmowę z listy albo rozpocznij nową."}
      />
    );
  }
  return (
    <>
      <AppFrame focus={route.view === "inbox" ? "list" : "content"} banner={<ConnectionBanner status={status} />} list={
        <InboxPanel items={inbox.items} state={inbox.state} activeId={activeId} me={me} names={names} onNew={() => setCreating(true)} onRetry={() => void inbox.reload()} />
      }>
        {content}
      </AppFrame>
      <NewConversationDialog api={api} open={creating} onCreated={created} onClose={() => setCreating(false)} />
    </>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
