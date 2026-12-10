// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/cloud-web/src/components/file-browser/use-file-browser.ts
// Responsibility:   Implements use-file-browser.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useEffect, useMemo, useState } from "react";
import type { CloudApi } from "../../api/client.ts";
import type { FileItem } from "../../api/types.ts";
import type { FileTableActions } from "../file-table/file-table.tsx";
import { rowId } from "../file-table/file-table.tsx";
import { useFileActions, type FileActions } from "./use-file-actions.ts";
import { useFolder, type FolderState } from "./use-folder.ts";
import { useUploads, type UploadsState } from "./use-uploads.ts";

/** Typ wyznacza otwarte okno widoku plików. */
export type BrowserDialog =
  | { kind: "none" }
  | { kind: "create" }
  | { kind: "rename"; item: FileItem }
  | { kind: "delete" }
  | { kind: "share"; item: FileItem };

/** Interfejs opisuje pełny stan widoku plików. */
export interface FileBrowserState {
  folder: FolderState;
  uploads: UploadsState;
  actions: FileActions;
  tableActions: FileTableActions;
  selected: FileItem[];
  selectedIds: string[];
  setSelectedIds: (ids: string[]) => void;
  dialog: BrowserDialog;
  setDialog: (dialog: BrowserDialog) => void;
}

/** Hak łączy zawartość folderu, przesyłanie, zaznaczenie i okna widoku plików. */
export function useFileBrowser(api: CloudApi, path: string, onNavigate: (path: string) => void): FileBrowserState {
  const folder = useFolder(api, path);
  const uploads = useUploads(api, folder.reload);
  const actions = useFileActions(api, path, folder.reload);
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [dialog, setDialog] = useState<BrowserDialog>({ kind: "none" });

  useEffect(() => {
    setSelectedIds([]);
  }, [path, folder.items]);

  const selected = useMemo(
    () => folder.items.filter((item) => selectedIds.includes(rowId(item))),
    [folder.items, selectedIds],
  );

  const tableActions = useMemo<FileTableActions>(
    () => ({
      open: (item) => {
        onNavigate(item.path);
      },
      contentUrl: (item) => api.contentUrl(item.path, true),
      share: (item) => {
        setDialog({ kind: "share", item });
      },
      rename: (item) => {
        setDialog({ kind: "rename", item });
      },
    }),
    [api, onNavigate],
  );

  return { folder, uploads, actions, tableActions, selected, selectedIds, setSelectedIds, dialog, setDialog };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
