// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/cloud-web/src/components/trash-view/trash-view.tsx
// Responsibility:   Implements trash-view.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useMemo, useState, type ReactNode } from "react";
import { Button, Dialog, EmptyState, Table, type TableColumn } from "@nexus/design-react";
import type { CloudApi } from "../../api/client.ts";
import type { TrashEntry } from "../../api/types.ts";
import { formatBytes, formatDate } from "../../format.ts";
import { useTrash, type TrashState } from "./use-trash.ts";
import "./trash-view.css";

/** Interfejs opisuje właściwości widoku kosza. */
export interface TrashViewProps {
  api: CloudApi;
  onChanged: () => void;
}

type Pending = { kind: "none" } | { kind: "purge"; entry: TrashEntry } | { kind: "empty" };

function actionsCell(entry: TrashEntry, trash: TrashState, ask: (pending: Pending) => void): ReactNode {
  return (
    <span className="trash-view-actions">
      <Button size="sm" variant="secondary" onClick={() => trash.restore(entry)}>
        Przywróć
      </Button>
      <Button size="sm" variant="ghost" onClick={() => ask({ kind: "purge", entry })}>
        Usuń trwale
      </Button>
    </span>
  );
}

function columnsOf(trash: TrashState, ask: (pending: Pending) => void): TableColumn<TrashEntry>[] {
  return [
    { key: "name", label: "Nazwa", render: (entry) => entry.name },
    { key: "origin", label: "Pierwotne położenie", render: (entry) => entry.original_path },
    { key: "size", label: "Rozmiar", numeric: true, width: "8rem", render: (entry) => formatBytes(entry.size_bytes) },
    { key: "deleted", label: "Usunięto", width: "12rem", render: (entry) => formatDate(entry.deleted_at) },
    { key: "actions", label: "Działania", width: "14rem", render: (entry) => actionsCell(entry, trash, ask) },
  ];
}

/** Komponent pokazuje zawartość kosza z przywracaniem, trwałym usuwaniem i opróżnianiem kosza. */
export function TrashView({ api, onChanged }: TrashViewProps) {
  const trash = useTrash(api, onChanged);
  const [pending, setPending] = useState<Pending>({ kind: "none" });
  const columns = useMemo(() => columnsOf(trash, setPending), [trash]);
  const close = () => setPending({ kind: "none" });
  const target = pending.kind === "purge" ? `„${pending.entry.name}”` : "wszystkie elementy kosza";
  return (
    <section className="trash-view" aria-labelledby="trash-view-title">
      <div className="trash-view-header">
        <h1 id="trash-view-title" className="trash-view-title">Kosz</h1>
        <Button variant="danger" disabled={trash.items.length === 0} onClick={() => setPending({ kind: "empty" })}>
          Opróżnij kosz
        </Button>
      </div>
      <p className="trash-view-note">Elementy w koszu zajmują miejsce na koncie, dopóki ich trwale nie usuniesz.</p>
      <Table
        label="Elementy w koszu"
        columns={columns}
        rows={trash.items}
        rowId={(entry) => entry.item_id}
        loading={trash.loading}
        empty={trash.error === undefined
          ? <EmptyState variant="empty" title="Kosz jest pusty" headingLevel={2} />
          : <EmptyState variant="error" title="Nie wczytano kosza" description={trash.error} headingLevel={2} primaryAction={{ label: "Spróbuj ponownie", onSelect: trash.reload }} />}
      />
      <Dialog
        open={pending.kind !== "none"}
        onOpenChange={(open) => { if (!open) close(); }}
        variant="destructive"
        title="Usunąć trwale?"
        description={`Operacja usunie ${target} bez możliwości przywrócenia.`}
        confirmLabel="Usuń trwale"
        cancelLabel="Anuluj"
        onConfirm={async () => {
          await (pending.kind === "purge" ? trash.purge(pending.entry) : trash.empty());
          close();
        }}
      />
    </section>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
