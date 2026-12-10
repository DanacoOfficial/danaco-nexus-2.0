// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/components/members-sheet/members-sheet.tsx
// Responsibility:   Implements members-sheet.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useCallback, useEffect, useState } from "react";
import { Avatar, Button, Menu, Sheet, type MenuItemData } from "@nexus/design-react";
import type { ChatApi } from "../../api/client.ts";
import { messageOf } from "../../api/problem.ts";
import type { Conversation, LookupResult, Member, Role } from "../../api/types.ts";
import { personLabel } from "../../format.ts";
import { AddressField } from "../address-field/address-field.tsx";
import "./members-sheet.css";

/** Interfejs opisuje właściwości panelu członków grupy. */
export interface MembersSheetProps {
  api: ChatApi;
  open: boolean;
  conversation: Conversation;
  me: string | undefined;
  names: ReadonlyMap<string, string>;
  onPeople: (people: LookupResult[]) => void;
  onClose: () => void;
}

const ROLE_LABELS: Record<Role, string> = { owner: "Właściciel grupy", admin: "Administrator", member: "Członek" };

function memberActions(member: Member, myRole: Role, run: (action: () => Promise<void>) => void, api: ChatApi, id: string): MenuItemData[] {
  const items: MenuItemData[] = [];
  if (myRole === "owner" && member.role !== "owner") {
    const next: Role = member.role === "admin" ? "member" : "admin";
    items.push({
      id: "role",
      label: next === "admin" ? "Nadaj rolę administratora" : "Odbierz rolę administratora",
      onSelect: () => run(() => api.changeRole(id, member.user_id, next)),
    });
    items.push({ id: "owner", label: "Przekaż grupę", onSelect: () => run(() => api.changeRole(id, member.user_id, "owner")) });
  }
  if (myRole !== "member" && member.role !== "owner") {
    items.push({ id: "remove", label: "Usuń z grupy", destructive: true, onSelect: () => run(() => api.removeMember(id, member.user_id)) });
  }
  return items;
}

/** Komponent pokazuje członków grupy z rolami; właściciel i administrator dodają i usuwają członków. */
export function MembersSheet({ api, open, conversation, me, names, onPeople, onClose }: MembersSheetProps) {
  const [members, setMembers] = useState<Member[]>([]);
  const [error, setError] = useState<string | undefined>(undefined);
  const [adding, setAdding] = useState<LookupResult[]>([]);
  const load = useCallback(async () => setMembers(await api.members(conversation.id)), [api, conversation.id]);
  useEffect(() => {
    if (open) void load().catch((failure: unknown) => setError(messageOf(failure)));
  }, [open, load]);
  const run = (action: () => Promise<void>) => {
    action().then(load).then(() => setError(undefined), (failure: unknown) => setError(messageOf(failure)));
  };
  const manager = conversation.role !== "member" && !conversation.closed;
  const add = () =>
    run(async () => {
      await api.addMembers(conversation.id, adding.map((person) => person.sub));
      onPeople(adding);
      setAdding([]);
    });
  return (
    <Sheet open={open} onOpenChange={(next) => (next ? undefined : onClose())} title={`Członkowie (${String(members.length)})`}>
      <ul className="members-sheet-list">
        {members.map((member) => {
          const label = personLabel(member.user_id, me, names);
          const actions = memberActions(member, conversation.role, run, api, conversation.id);
          return (
            <li key={member.user_id} className="members-sheet-item">
              <Avatar name={label} size="md" />
              <span className="members-sheet-name">{label}</span>
              <span className="members-sheet-role">{member.state === "request" ? "Zaproszenie" : ROLE_LABELS[member.role]}</span>
              {actions.length > 0 && member.user_id !== me && (
                <Menu label={`Działania: ${label}`} align="end" trigger={<Button variant="ghost" size="sm">Zmień</Button>} items={actions} />
              )}
            </li>
          );
        })}
      </ul>
      {manager && (
        <div className="members-sheet-add">
          <AddressField api={api} label="Dodaj członka po adresie" single={false} people={adding} onChange={setAdding} />
          <Button variant="primary" onClick={add} disabled={adding.length === 0}>
            Dodaj do grupy
          </Button>
        </div>
      )}
      {error !== undefined && (
        <p className="members-sheet-error" role="alert">
          {error}
        </p>
      )}
    </Sheet>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
