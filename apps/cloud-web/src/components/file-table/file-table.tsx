// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/cloud-web/src/components/file-table/file-table.tsx
// Responsibility:   Implements file-table.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useMemo, type ReactNode } from "react";
import { Button, EmptyState, Table, type TableColumn } from "@nexus/design-react";
import type { FileItem } from "../../api/types.ts";
import { formatBytes, formatDate } from "../../format.ts";
import "./file-table.css";

/** Interfejs opisuje działania dostępne dla wiersza tabeli plików. */
export interface FileTableActions {
  open: (item: FileItem) => void;
  contentUrl: (item: FileItem) => string;
  share: (item: FileItem) => void;
  rename: (item: FileItem) => void;
}

/** Interfejs opisuje właściwości tabeli plików. */
export interface FileTableProps {
  items: readonly FileItem[];
  loading: boolean;
  selectedIds: readonly string[];
  onSelectionChange: (ids: string[]) => void;
  actions: FileTableActions;
  empty: ReactNode;
}

function nameCell(item: FileItem, actions: FileTableActions): ReactNode {
  if (item.type === "folder") {
    return (
      <button type="button" className="file-table-name" data-kind="folder" onClick={() => actions.open(item)}>
        {item.name}
      </button>
    );
  }
  return (
    <a className="file-table-name" data-kind="file" href={actions.contentUrl(item)} target="_blank" rel="noopener">
      {item.name}
    </a>
  );
}

function actionCell(item: FileItem, actions: FileTableActions): ReactNode {
  return (
    <span className="file-table-actions">
      <Button size="sm" variant="ghost" onClick={() => actions.share(item)}>
        Udostępnij
      </Button>
      <Button size="sm" variant="ghost" onClick={() => actions.rename(item)}>
        Zmień nazwę
      </Button>
    </span>
  );
}

function columnsOf(actions: FileTableActions): TableColumn<FileItem>[] {
  return [
    { key: "name", label: "Nazwa", render: (item) => nameCell(item, actions) },
    {
      key: "size",
      label: "Rozmiar",
      numeric: true,
      width: "8rem",
      render: (item) => (item.type === "folder" ? "—" : formatBytes(item.size_bytes)),
    },
    { key: "modified", label: "Zmodyfikowano", width: "12rem", render: (item) => formatDate(item.modified_at) },
    { key: "actions", label: "Działania", width: "14rem", render: (item) => actionCell(item, actions) },
  ];
}

/** Funkcja zwraca identyfikator wiersza tabeli plików. */
export function rowId(item: FileItem): string {
  return String(item.file_id);
}

/** Komponent pokazuje zawartość folderu w tabeli z zaznaczaniem wierszy i działaniami. */
export function FileTable({ items, loading, selectedIds, onSelectionChange, actions, empty }: FileTableProps) {
  const columns = useMemo(() => columnsOf(actions), [actions]);
  return (
    <div className="file-table">
      <Table
        label="Pliki i foldery"
        columns={columns}
        rows={items}
        rowId={rowId}
        loading={loading}
        selectedIds={selectedIds}
        onSelectionChange={onSelectionChange}
        empty={empty ?? <EmptyState title="Folder jest pusty" />}
      />
    </div>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
