// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/components/thread-dialogs/thread-dialogs.tsx
// Responsibility:   Implements thread-dialogs.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { Dialog } from "@nexus/design-react";
import type { Conversation, Message } from "../../api/types.ts";
import type { ConversationActions } from "../../state/use-conversation-actions.ts";
import { MAX_MESSAGE_LENGTH } from "../composer/composer.tsx";
import { ReportDialog } from "../report-dialog/report-dialog.tsx";
import { TextDialog } from "../text-dialog/text-dialog.tsx";

/** Typ opisuje okno otwarte w widoku rozmowy. */
export type ThreadDialog =
  | { kind: "rename" }
  | { kind: "edit"; message: Message }
  | { kind: "report"; message: Message | undefined }
  | { kind: "leave" }
  | { kind: "block" };

/** Interfejs opisuje właściwości okien widoku rozmowy. */
export interface ThreadDialogsProps {
  dialog: ThreadDialog | undefined;
  conversation: Conversation;
  title: string;
  actions: ConversationActions;
  onEdit: (messageId: string, text: string) => Promise<void>;
  onClose: () => void;
}

function leaveText(conversation: Conversation): { title: string; description: string; confirm: string } {
  if (conversation.kind === "direct") {
    return {
      title: "Ukryć rozmowę?",
      description: "Rozmowa zniknie z listy. Wróci, gdy rozmówca napisze nową wiadomość.",
      confirm: "Ukryj rozmowę",
    };
  }
  if (conversation.role === "owner") {
    return {
      title: "Zamknąć grupę?",
      description: "Grupa zostanie zamknięta dla wszystkich członków. Historia zostanie, ale nikt nie napisze nowej wiadomości.",
      confirm: "Zamknij grupę",
    };
  }
  return { title: "Opuścić grupę?", description: "Nie otrzymasz nowych wiadomości z tej grupy.", confirm: "Opuść grupę" };
}

function renderConfirms(kind: ThreadDialog["kind"] | undefined, props: ThreadDialogsProps) {
  const { conversation, title, actions, onClose } = props;
  const leave = leaveText(conversation);
  const change = (open: boolean) => {
    if (!open) onClose();
  };
  const confirm = (action: () => Promise<void>) => async () => {
    await action();
    onClose();
  };
  return (
    <>
      <Dialog
        open={kind === "leave"}
        onOpenChange={change}
        variant="destructive"
        title={leave.title}
        description={leave.description}
        confirmLabel={leave.confirm}
        onConfirm={confirm(actions.leave)}
      />
      <Dialog
        open={kind === "block"}
        onOpenChange={change}
        variant="destructive"
        title={`Zablokować: ${title}?`}
        description="Ta osoba nie napisze do Ciebie i nie doda Cię do grupy. Rozmowa zniknie z listy. Blokadę zdejmiesz w ustawieniach czatu."
        confirmLabel="Zablokuj"
        onConfirm={confirm(actions.block)}
      />
    </>
  );
}

function renderTextDialogs(props: ThreadDialogsProps) {
  const { dialog, conversation, actions, onEdit, onClose } = props;
  const editing = dialog?.kind === "edit" ? dialog.message : undefined;
  return (
    <>
      <TextDialog
        open={dialog?.kind === "rename"}
        title="Zmień nazwę grupy"
        label="Nazwa grupy"
        confirmLabel="Zapisz"
        initialValue={conversation.title ?? ""}
        maxLength={100}
        onSubmit={actions.rename}
        onClose={onClose}
      />
      <TextDialog
        open={editing !== undefined}
        title="Edytuj wiadomość"
        label="Treść wiadomości"
        confirmLabel="Zapisz zmiany"
        initialValue={editing?.body ?? ""}
        maxLength={MAX_MESSAGE_LENGTH}
        multiline
        onSubmit={(text) => (editing === undefined ? Promise.resolve() : onEdit(editing.id, text))}
        onClose={onClose}
      />
    </>
  );
}

/** Komponent pokazuje okna widoku rozmowy: zmianę nazwy, edycję, zgłoszenie oraz potwierdzenia wyjścia i blokady. */
export function ThreadDialogs(props: ThreadDialogsProps) {
  const { dialog, title, actions, onClose } = props;
  const reported = dialog?.kind === "report" ? dialog.message : undefined;
  return (
    <>
      {renderTextDialogs(props)}
      <ReportDialog
        open={dialog?.kind === "report"}
        subject={reported === undefined ? title : "wskazana wiadomość"}
        onSubmit={(reason, comment) => actions.report(reason, comment, reported === undefined ? [] : [reported.id])}
        onClose={onClose}
      />
      {renderConfirms(dialog?.kind, props)}
    </>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
