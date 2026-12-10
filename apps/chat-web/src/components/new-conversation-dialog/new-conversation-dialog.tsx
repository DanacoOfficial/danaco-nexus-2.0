// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/components/new-conversation-dialog/new-conversation-dialog.tsx
// Responsibility:   Implements new-conversation-dialog.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useEffect, useState } from "react";
import { Dialog, Tabs, TextField } from "@nexus/design-react";
import type { ChatApi } from "../../api/client.ts";
import { messageOf } from "../../api/problem.ts";
import type { Conversation, LookupResult } from "../../api/types.ts";
import { AddressField } from "../address-field/address-field.tsx";
import "./new-conversation-dialog.css";

/** Interfejs opisuje właściwości okna nowej rozmowy. */
export interface NewConversationDialogProps {
  api: ChatApi;
  open: boolean;
  onCreated: (conversation: Conversation, people: LookupResult[]) => void;
  onClose: () => void;
}

type Kind = "direct" | "group";

const TABS: readonly { value: Kind; label: string }[] = [
  { value: "direct", label: "Rozmowa" },
  { value: "group", label: "Grupa" },
];

function problem(kind: Kind, people: readonly LookupResult[], title: string): string | undefined {
  if (people.length === 0) return "Dodaj co najmniej jedną osobę.";
  if (kind === "group" && title.trim() === "") return "Podaj nazwę grupy.";
  return undefined;
}

function useDraft(open: boolean) {
  const [kind, setKind] = useState<Kind>("direct");
  const [people, setPeople] = useState<LookupResult[]>([]);
  const [title, setTitle] = useState("");
  const [error, setError] = useState<string | undefined>(undefined);
  useEffect(() => {
    if (open) {
      setKind("direct");
      setPeople([]);
      setTitle("");
      setError(undefined);
    }
  }, [open]);
  return { kind, setKind, people, setPeople, title, setTitle, error, setError };
}

/** Komponent zakłada rozmowę z jedną osobą albo grupę z nazwą i członkami wskazanymi po adresie. */
export function NewConversationDialog({ api, open, onCreated, onClose }: NewConversationDialogProps) {
  const { kind, setKind, people, setPeople, title, setTitle, error, setError } = useDraft(open);
  const submit = async () => {
    const invalid = problem(kind, people, title);
    if (invalid !== undefined) {
      setError(invalid);
      return;
    }
    try {
      const ids = people.map((person) => person.sub);
      const created = kind === "group" ? await api.createGroup(title.trim(), ids) : await api.createDirect(ids[0] ?? "");
      onCreated(created, people);
      onClose();
    } catch (failure) {
      setError(messageOf(failure));
    }
  };
  return (
    <Dialog
      open={open}
      onOpenChange={(next) => {
        if (!next) onClose();
      }}
      variant="form"
      title="Nowa rozmowa"
      confirmLabel={kind === "group" ? "Utwórz grupę" : "Rozpocznij rozmowę"}
      dirty={people.length > 0 || title !== ""}
      onConfirm={submit}
    >
      <div className="new-conversation-dialog-fields">
        <Tabs
          label="Rodzaj rozmowy"
          items={TABS}
          value={kind}
          onChange={(next) => {
            setKind(next);
            setPeople((current) => (next === "direct" ? current.slice(0, 1) : current));
          }}
        />
        {kind === "group" && <TextField label="Nazwa grupy" value={title} onChange={setTitle} maxLength={120} />}
        <AddressField
          api={api}
          label={kind === "group" ? "Adres członka" : "Adres osoby"}
          single={kind === "direct"}
          people={people}
          onChange={setPeople}
        />
        {error !== undefined && (
          <p className="new-conversation-dialog-error" role="alert">
            {error}
          </p>
        )}
        <p className="new-conversation-dialog-hint">
          Nowa osoba dostanie prośbę o rozmowę i odpowie po jej przyjęciu.
        </p>
      </div>
    </Dialog>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
