// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/agent-web/src/components/agent-thread/agent-thread.tsx
// Responsibility:   Implements agent-thread.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl

import { useMemo, useState } from "react";
import { Button, Dialog, IconButton, Menu, Spinner, type MenuItemData } from "@nexus/design-react";
import { IconArrowLeft, IconMoreVertical } from "@nexus/design-icons/react";
import type { AgentApi } from "../../api/client.ts";
import type { HistoryItem } from "../../api/types.ts";
import { historyTools, isFinished, turnText, type LiveTurn } from "../../state/live-turn.ts";
import { useAgentThread } from "../../state/use-agent-thread.ts";
import { useRunStream } from "../../state/use-run-stream.ts";
import { AgentComposer } from "../agent-composer/agent-composer.tsx";
import { AgentMessage } from "../agent-message/agent-message.tsx";
import { AgentStarter } from "../agent-starter/agent-starter.tsx";
import { TextDialog } from "../text-dialog/text-dialog.tsx";
import { ToolActivity } from "../tool-activity/tool-activity.tsx";
import "./agent-thread.css";

/** Interfejs opisuje właściwości widoku rozmowy z agentem. */
export interface AgentThreadProps {
  api: AgentApi;
  id: string;
  onChanged: () => void;
  onDeleted: () => void;
}

function menuItems(open: (dialog: "rename" | "delete") => void): MenuItemData[] {
  return [
    { id: "rename", label: "Zmień nazwę", onSelect: () => open("rename") },
    { id: "delete", label: "Usuń rozmowę", destructive: true, onSelect: () => open("delete") },
  ];
}

const STATUS_TEXT: Readonly<Record<string, string>> = {
  queued: "Agent zaczyna pracę…",
  running: "Agent pracuje…",
  failed: "Przebieg zakończył się błędem.",
  cancelled: "Przebieg zatrzymany.",
};

function renderLive(turn: LiveTurn | null, pending: string | null) {
  if (turn === null) return null;
  const status = isFinished(turn) && turn.status === "done" ? "" : (turn.error || STATUS_TEXT[turn.status] || "");
  return (
    <>
      {pending !== null && <AgentMessage role="user" text={pending} />}
      <AgentMessage
        role="assistant"
        text={turnText(turn)}
        footer={
          <>
            <ToolActivity tools={turn.tools} />
            {status !== "" && (
              <p className="agent-thread-status" role="status">
                {!isFinished(turn) && <Spinner size="sm" />}
                {status}
              </p>
            )}
          </>
        }
      />
    </>
  );
}

interface DialogsInput {
  api: AgentApi;
  id: string;
  title: string;
  dialog: "rename" | "delete" | null;
  close: () => void;
  onChanged: () => void;
  onDeleted: () => void;
}

function renderDialogs({ api, id, title, dialog, close, onChanged, onDeleted }: DialogsInput) {
  return (
    <>
      <TextDialog
        open={dialog === "rename"}
        title="Zmień nazwę rozmowy"
        label="Nazwa"
        confirmLabel="Zapisz"
        initialValue={title}
        maxLength={200}
        onSubmit={async (value) => {
          await api.rename(id, value);
          onChanged();
        }}
        onClose={close}
      />
      <Dialog
        open={dialog === "delete"}
        onOpenChange={(open) => {
          if (!open) close();
        }}
        variant="destructive"
        title="Usunąć rozmowę?"
        description="Rozmowa, jej pliki i wpisy w bazie wiedzy znikną. Trwająca praca agenta zostanie zatrzymana."
        confirmLabel="Usuń"
        onConfirm={async () => {
          await api.remove(id);
          close();
          onDeleted();
        }}
      />
    </>
  );
}

function isEmpty(thread: ReturnType<typeof useAgentThread>, turn: LiveTurn | null): boolean {
  return thread.detail !== null && thread.items.length === 0 && turn === null && thread.pending === null;
}

function renderHistory(items: HistoryItem[]) {
  return items.map((item) => {
    const tools = historyTools(item.tools);
    return (
      <AgentMessage
        key={item.id}
        role={item.role}
        text={item.text}
        createdAt={item.created_at}
        footer={tools.length > 0 ? <ToolActivity tools={tools} /> : undefined}
      />
    );
  });
}

/** Komponent pokazuje rozmowę z agentem: historię, trwającą odpowiedź ze strumienia i pole polecenia. */
export function AgentThread({ api, id, onChanged, onDeleted }: AgentThreadProps) {
  const thread = useAgentThread(api, id, onChanged);
  const source = useMemo(() => ({ eventsUrl: (runId: string) => api.eventsUrl(runId) }), [api]);
  const turn = useRunStream(source, thread.runId, () => void thread.settle());
  const [dialog, setDialog] = useState<"rename" | "delete" | null>(null);
  const title = thread.detail?.title ?? "";
  const busy = thread.runId !== null;
  const empty = isEmpty(thread, turn);
  return (
    <section className="agent-thread" aria-label={title || "Rozmowa z agentem"}>
      <header className="agent-thread-header">
        <a className="agent-thread-back" href="#/" aria-label="Rozmowy">
          <IconArrowLeft size={20} />
        </a>
        <h2 className="agent-thread-title">{title}</h2>
        <Menu
          label="Działania rozmowy"
          align="end"
          items={menuItems(setDialog)}
          trigger={<IconButton icon={<IconMoreVertical size={20} />} label="Działania rozmowy" variant="ghost" />}
        />
      </header>
      <div className="agent-thread-body">
        <div className="agent-thread-messages" aria-live="polite">
          {thread.olderCursor !== null && (
            <Button variant="ghost" onClick={() => void thread.loadOlder()}>
              Wcześniejsze wiadomości
            </Button>
          )}
          {empty && <AgentStarter disabled={busy} onPick={(text) => void thread.send(text)} />}
          {renderHistory(thread.items)}
          {renderLive(turn, thread.pending)}
          {thread.error !== null && (
            <p className="agent-thread-error" role="alert">
              {thread.error}
            </p>
          )}
        </div>
      </div>
      <AgentComposer
        busy={busy}
        disabledReason={thread.detail === null ? "Wczytywanie rozmowy…" : undefined}
        onSend={(text) => void thread.send(text)}
        onStop={() => void thread.stop()}
      />
      {renderDialogs({ api, id, title, dialog, close: () => setDialog(null), onChanged, onDeleted })}
    </section>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
