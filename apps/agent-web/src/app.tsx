// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/agent-web/src/app.tsx
// Responsibility:   Implements app.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl

import { useCallback, useEffect, useState } from "react";
import { EmptyState, useToast } from "@nexus/design-react";
import { IconAgent } from "@nexus/design-icons/react";
import type { AgentApi } from "./api/client.ts";
import { messageOf } from "./api/problem.ts";
import type { Conversation } from "./api/types.ts";
import { AgentConversations } from "./components/agent-conversations/agent-conversations.tsx";
import { AgentThread } from "./components/agent-thread/agent-thread.tsx";
import { AppFrame } from "./components/app-frame/app-frame.tsx";
import { conversationHash, parseRoute, type Route } from "./route.ts";

/** Interfejs opisuje właściwości aplikacji Nexus Agent. */
export interface AppProps {
  api: AgentApi;
}

function useRoute(): Route {
  const [route, setRoute] = useState(() => parseRoute(window.location.hash));
  useEffect(() => {
    const change = () => setRoute(parseRoute(window.location.hash));
    window.addEventListener("hashchange", change);
    return () => window.removeEventListener("hashchange", change);
  }, []);
  return route;
}

function useConversations(api: AgentApi): [Conversation[] | null, () => void] {
  const [conversations, setConversations] = useState<Conversation[] | null>(null);
  const toast = useToast();
  const refresh = useCallback(() => {
    api
      .conversations()
      .then(setConversations)
      .catch((failure: unknown) => toast.show({ variant: "error", title: "Nie wczytano rozmów", description: messageOf(failure) }));
  }, [api, toast]);
  useEffect(refresh, [refresh]);
  return [conversations, refresh];
}

/** Komponent łączy listę rozmów z agentem z widokiem otwartej rozmowy. */
export function App({ api }: AppProps) {
  const route = useRoute();
  const [conversations, refresh] = useConversations(api);
  const toast = useToast();
  const selectedId = route.view === "conversation" ? route.id : null;
  const createConversation = () => {
    api
      .createConversation(false)
      .then((created) => {
        refresh();
        window.location.hash = conversationHash(created.id);
      })
      .catch((failure: unknown) =>
        toast.show({ variant: "error", title: "Nie utworzono rozmowy", description: messageOf(failure) }),
      );
  };
  const list = <AgentConversations conversations={conversations} selectedId={selectedId} onNew={createConversation} />;
  return (
    <AppFrame focus={selectedId === null ? "list" : "content"} banner={null} list={list}>
      {selectedId === null ? (
        <EmptyState
          icon={<IconAgent size={40} />}
          title="Wybierz rozmowę albo zacznij nową"
          description="Agent wykonuje zadania krok po kroku: szuka informacji, pracuje na plikach i przygotowuje wyniki."
          headingLevel={2}
        />
      ) : (
        <AgentThread
          key={selectedId}
          api={api}
          id={selectedId}
          onChanged={refresh}
          onDeleted={() => {
            refresh();
            window.location.hash = "#/";
          }}
        />
      )}
    </AppFrame>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
