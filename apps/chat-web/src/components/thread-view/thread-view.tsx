// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/components/thread-view/thread-view.tsx
// Responsibility:   Implements thread-view.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useCallback, useState } from "react";
import { Button, Skeleton } from "@nexus/design-react";
import type { ChatApi } from "../../api/client.ts";
import type { Conversation, LookupResult } from "../../api/types.ts";
import { conversationTitle, personLabel } from "../../format.ts";
import { useConversationActions, type ConversationEffects } from "../../state/use-conversation-actions.ts";
import { useMarkRead } from "../../state/use-mark-read.ts";
import { useThread, type Thread } from "../../state/use-thread.ts";
import { useTyping } from "../../state/use-typing.ts";
import { Composer } from "../composer/composer.tsx";
import { MembersSheet } from "../members-sheet/members-sheet.tsx";
import { MessageList } from "../message-list/message-list.tsx";
import { RequestBanner } from "../request-banner/request-banner.tsx";
import { ThreadDialogs, type ThreadDialog } from "../thread-dialogs/thread-dialogs.tsx";
import { ThreadHeader, type ThreadCommand } from "../thread-header/thread-header.tsx";
import "./thread-view.css";

/** Interfejs opisuje właściwości widoku rozmowy. */
export interface ThreadViewProps extends ConversationEffects {
  api: ChatApi;
  conversation: Conversation;
  me: string | undefined;
  names: ReadonlyMap<string, string>;
  onRead: (seq: number) => void;
  onPeople: (people: LookupResult[]) => void;
}

function subtitle(conversation: Conversation, typists: readonly string[], label: (sub: string) => string): string {
  if (typists.length === 1 && typists[0] !== undefined) return `${label(typists[0])} pisze…`;
  if (typists.length > 1) return `Pisze ${String(typists.length)} osoby…`;
  if (conversation.closed) return "Grupa zamknięta";
  if (conversation.state === "request") return "Prośba o rozmowę";
  if (conversation.kind === "group") return `Członkowie: ${String(conversation.member_ids.length)}`;
  return "Rozmowa bezpośrednia";
}

function composerBlock(conversation: Conversation): string | undefined {
  if (conversation.closed) return "Grupa jest zamknięta. Nie można wysyłać wiadomości.";
  if (conversation.state === "request") return "Zaakceptuj prośbę, aby odpowiedzieć.";
  return undefined;
}

function othersReadSeq(thread: Thread, me: string | undefined): number {
  let seq = 0;
  for (const [sub, value] of thread.readBy) if (sub !== me) seq = Math.max(seq, value);
  return seq;
}

const DIALOGS: Partial<Record<ThreadCommand, ThreadDialog>> = {
  rename: { kind: "rename" },
  report: { kind: "report", message: undefined },
  leave: { kind: "leave" },
  block: { kind: "block" },
};

function renderBody(thread: Thread, props: ThreadViewProps, onDialog: (dialog: ThreadDialog) => void) {
  const { conversation, me, names } = props;
  if (thread.loading) return <Skeleton shape="text" lines={6} className="thread-view-loading" />;
  if (thread.failed) {
    return (
      <div className="thread-view-error" role="alert">
        <p>Nie udało się wczytać wiadomości.</p>
        <Button variant="secondary" onClick={() => window.location.reload()}>
          Odśwież stronę
        </Button>
      </div>
    );
  }
  return (
    <MessageList
      messages={thread.messages}
      pending={thread.pending}
      hasOlder={thread.hasOlder}
      me={me}
      group={conversation.kind === "group"}
      names={names}
      readSeq={othersReadSeq(thread, me)}
      onLoadOlder={() => void thread.loadOlder()}
      onRetry={(id) => void thread.retry(id)}
      onDiscard={thread.discard}
      onEdit={(message) => onDialog({ kind: "edit", message })}
      onDelete={(message, scope) => void thread.remove(message.id, scope)}
      onReport={(message) => onDialog({ kind: "report", message })}
    />
  );
}

/** Komponent pokazuje rozmowę: nagłówek, prośbę o rozmowę, wiadomości, pole wiadomości i okna działań. */
export function ThreadView(props: ThreadViewProps) {
  const { api, conversation, me, names } = props;
  const thread = useThread(api, conversation.id);
  const typing = useTyping(conversation.id);
  const actions = useConversationActions(api, conversation, me, props);
  const [dialog, setDialog] = useState<ThreadDialog | undefined>(undefined);
  const [members, setMembers] = useState(false);
  const latest = thread.messages.at(-1)?.seq ?? 0;
  useMarkRead(api, conversation.id, latest, conversation.last_read_seq, props.onRead);
  const title = conversationTitle(conversation, me, names);
  const label = useCallback((sub: string) => personLabel(sub, me, names), [me, names]);
  const command = (next: ThreadCommand) => {
    if (next === "members") setMembers(true);
    else if (next === "mute" || next === "unmute") void actions.mute(next === "mute");
    else if (next === "archive") void actions.archive();
    else setDialog(DIALOGS[next]);
  };
  return (
    <section className="thread-view" aria-label={`Rozmowa: ${title}`}>
      <ThreadHeader conversation={conversation} title={title} subtitle={subtitle(conversation, typing.typists, label)} onCommand={command} />
      {conversation.state === "request" && (
        <RequestBanner sender={title} busy={false} onAccept={() => void actions.accept()} onDecline={() => void actions.decline()} onBlock={() => setDialog({ kind: "block" })} />
      )}
      <div className="thread-view-body">{renderBody(thread, props, setDialog)}</div>
      {thread.loading || thread.failed ? null : (
        <Composer disabledReason={composerBlock(conversation)} onSend={(text) => void thread.send(text)} onTyping={typing.notify} />
      )}
      <ThreadDialogs dialog={dialog} conversation={conversation} title={title} actions={actions} onEdit={thread.edit} onClose={() => setDialog(undefined)} />
      {conversation.kind === "group" && (
        <MembersSheet api={api} open={members} conversation={conversation} me={me} names={names} onPeople={props.onPeople} onClose={() => setMembers(false)} />
      )}
    </section>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
