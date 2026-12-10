// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/state/use-conversation-actions.ts
// Responsibility:   Implements use-conversation-actions.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useMemo } from "react";
import { useToast, type ToastApi } from "@nexus/design-react";
import type { ChatApi, MembershipChange } from "../api/client.ts";
import { messageOf } from "../api/problem.ts";
import type { Conversation, ReportReason } from "../api/types.ts";

/** Stała podaje czas wyciszenia rozmowy z menu nagłówka: 8 godzin. */
export const MUTE_MS = 8 * 60 * 60 * 1000;

/** Interfejs opisuje skutki działań na rozmowie widoczne w liście rozmów. */
export interface ConversationEffects {
  onConversation: (conversation: Conversation) => void;
  onRemoved: (id: string) => void;
}

/** Interfejs opisuje działania na rozmowie wywoływane z nagłówka, banera prośby i okien. */
export interface ConversationActions {
  mute: (muted: boolean) => Promise<void>;
  archive: () => Promise<void>;
  rename: (title: string) => Promise<void>;
  leave: () => Promise<void>;
  block: () => Promise<void>;
  accept: () => Promise<void>;
  decline: () => Promise<void>;
  report: (reason: ReportReason, comment: string, messageIds: string[]) => Promise<void>;
}

/** Funkcja zwraca rozmówcę rozmowy bezpośredniej. */
export function otherMember(conversation: Conversation, me: string | undefined): string | undefined {
  return conversation.member_ids.find((sub) => sub !== me);
}

/** Hook zwraca działania na rozmowie; błąd każdego działania trafia do dymka powiadomienia. */
export function useConversationActions(
  api: ChatApi,
  conversation: Conversation,
  me: string | undefined,
  effects: ConversationEffects,
): ConversationActions {
  const toast = useToast();
  return useMemo(() => buildActions(api, conversation, me, effects, toast), [api, conversation, me, effects, toast]);
}

interface Context {
  api: ChatApi;
  conversation: Conversation;
  me: string | undefined;
  effects: ConversationEffects;
  toast: ToastApi;
}

function reportAction({ api, conversation, me, toast }: Context): ConversationActions["report"] {
  const other = conversation.kind === "direct" ? otherMember(conversation, me) : undefined;
  return async (reason, comment, messageIds) => {
    await api.report({
      conversation_id: conversation.id,
      message_ids: messageIds,
      reason,
      ...(other === undefined ? {} : { reported_user_id: other }),
      ...(comment === "" ? {} : { comment }),
    });
    toast.show({ variant: "success", title: "Wysłano zgłoszenie", description: "Zespół moderacji je sprawdzi." });
  };
}

function leaveAction({ api, conversation, me, effects }: Context): () => Promise<void> {
  return async () => {
    if (conversation.kind === "group" && conversation.role !== "owner" && me !== undefined) {
      await api.removeMember(conversation.id, me);
    } else {
      await api.hide(conversation.id);
    }
    effects.onRemoved(conversation.id);
  };
}

function buildActions(api: ChatApi, conversation: Conversation, me: string | undefined, effects: ConversationEffects, toast: ToastApi): ConversationActions {
  const context = { api, conversation, me, effects, toast };
  const { id } = conversation;
  const guarded = (action: () => Promise<void>, done?: string) => async () => {
    try {
      await action();
      if (done !== undefined) toast.show({ variant: "success", title: done });
    } catch (failure) {
      toast.show({ variant: "error", title: "Działanie nie powiodło się", description: messageOf(failure) });
    }
  };
  const update = async (change: MembershipChange) => {
    effects.onConversation(await api.membership(id, change));
  };
  const other = otherMember(conversation, me);
  return {
    mute: (muted: boolean) => guarded(() => update({ muted_until: muted ? new Date(Date.now() + MUTE_MS).toISOString() : null }))(),
    archive: guarded(() => update({ archived: !conversation.archived }), conversation.archived ? "Przywrócono rozmowę" : "Zarchiwizowano rozmowę"),
    rename: async (title: string) => effects.onConversation(await api.rename(id, title)),
    leave: guarded(leaveAction(context)),
    block: guarded(async () => {
      if (other !== undefined) await api.block(other);
      await api.hide(id);
      effects.onRemoved(id);
    }, "Zablokowano osobę"),
    accept: guarded(async () => {
      await api.decideRequest(id, true);
      effects.onConversation(await api.conversation(id));
    }),
    decline: guarded(async () => {
      await api.decideRequest(id, false);
      effects.onRemoved(id);
    }),
    report: reportAction(context),
  };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
