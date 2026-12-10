// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/cloud-web/src/components/file-browser/file-browser.tsx
// Responsibility:   Implements file-browser.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useState } from "react";
import { Button, EmptyState } from "@nexus/design-react";
import type { CloudApi } from "../../api/client.ts";
import { crumbsOf } from "../../format.ts";
import { FileDialogs } from "../file-dialogs/file-dialogs.tsx";
import { FileTable } from "../file-table/file-table.tsx";
import { FileToolbar } from "../file-toolbar/file-toolbar.tsx";
import { PathBar } from "../path-bar/path-bar.tsx";
import { UploadQueue } from "../upload-queue/upload-queue.tsx";
import { useFileBrowser } from "./use-file-browser.ts";
import "./file-browser.css";

/** Interfejs opisuje właściwości widoku plików. */
export interface FileBrowserProps {
  api: CloudApi;
  path: string;
  onNavigate: (path: string) => void;
}

/** Komponent pokazuje zawartość folderu z przesyłaniem, zaznaczaniem i działaniami na plikach. */
export function FileBrowser({ api, path, onNavigate }: FileBrowserProps) {
  const state = useFileBrowser(api, path, onNavigate);
  const { folder, uploads, actions, selected } = state;
  const [dragging, setDragging] = useState(false);
  const close = () => {
    state.setDialog({ kind: "none" });
  };
  const empty = folder.error === undefined
    ? <EmptyState variant="empty" title="Folder jest pusty" description="Przeciągnij pliki tutaj albo użyj przycisku Prześlij pliki." headingLevel={2} />
    : <EmptyState variant="error" title="Nie wczytano folderu" description={folder.error} headingLevel={2} primaryAction={{ label: "Spróbuj ponownie", onSelect: folder.reload }} />;
  return (
    <section
      className="file-browser"
      aria-label="Pliki"
      data-dragging={dragging ? "" : undefined}
      onDragOver={(event) => {
        event.preventDefault();
        setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={(event) => {
        event.preventDefault();
        setDragging(false);
        const files = Array.from(event.dataTransfer.files);
        if (files.length > 0) void uploads.send(files, path);
      }}
    >
      {path !== "/" && <PathBar path={path} onNavigate={onNavigate} />}
      <h1 className="file-browser-title">{crumbsOf(path).at(-1)?.name}</h1>
      <FileToolbar
        selectedCount={selected.length}
        onUpload={(files) => void uploads.send(files, path)}
        onCreateFolder={() => state.setDialog({ kind: "create" })}
        onDownload={() => void actions.download(selected)}
        onDelete={() => state.setDialog({ kind: "delete" })}
      />
      <UploadQueue entries={uploads.entries} />
      <FileTable items={folder.items} loading={folder.loading} selectedIds={state.selectedIds} onSelectionChange={state.setSelectedIds} actions={state.tableActions} empty={empty} />
      {folder.hasMore && <Button variant="secondary" className="file-browser-more" onClick={folder.loadMore}>Wczytaj więcej</Button>}
      <FileDialogs api={api} dialog={state.dialog} selected={selected} actions={actions} onClose={close} />
    </section>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
