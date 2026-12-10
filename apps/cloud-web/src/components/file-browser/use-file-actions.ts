// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/cloud-web/src/components/file-browser/use-file-actions.ts
// Responsibility:   Implements use-file-actions.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useCallback } from "react";
import { useToast } from "@nexus/design-react";
import type { CloudApi } from "../../api/client.ts";
import { messageOf } from "../../api/problem.ts";
import type { FileItem } from "../../api/types.ts";
import { joinPath, parentOf } from "../../format.ts";

/** Interfejs opisuje operacje na elementach folderu wywoływane z widoku plików. */
export interface FileActions {
  createFolder: (name: string) => Promise<void>;
  rename: (item: FileItem, name: string) => Promise<void>;
  remove: (items: readonly FileItem[]) => Promise<void>;
  download: (items: readonly FileItem[]) => Promise<void>;
}

/** Funkcja zapisuje obiekt Blob na dysku użytkownika pod wskazaną nazwą. */
export function saveBlob(blob: Blob, name: string): void {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = name;
  anchor.click();
  setTimeout(() => {
    URL.revokeObjectURL(url);
  }, 0);
}

/** Hak udostępnia operacje na elementach folderu i zgłasza ich wynik powiadomieniem. */
export function useFileActions(api: CloudApi, folder: string, onChanged: () => void): FileActions {
  const toast = useToast();

  const createFolder = useCallback(
    async (name: string) => {
      await api.createFolder(joinPath(folder, name));
      toast.show({ variant: "success", title: `Utworzono folder „${name}”` });
      onChanged();
    },
    [api, folder, onChanged, toast],
  );

  const rename = useCallback(
    async (item: FileItem, name: string) => {
      await api.move(item.path, joinPath(parentOf(item.path), name));
      toast.show({ variant: "success", title: `Zmieniono nazwę na „${name}”` });
      onChanged();
    },
    [api, onChanged, toast],
  );

  const remove = useCallback(
    async (items: readonly FileItem[]) => {
      try {
        const result = await api.remove(items.map((item) => item.path));
        toast.show({ variant: "success", title: `Przeniesiono do kosza: ${result.deleted.length}` });
      } catch (failure) {
        toast.show({ variant: "error", title: "Nie usunięto elementów", description: messageOf(failure) });
      }
      onChanged();
    },
    [api, onChanged, toast],
  );

  const download = useCallback(
    async (items: readonly FileItem[]) => {
      const [first] = items;
      if (first === undefined) return;
      if (items.length === 1 && first.type === "file") {
        window.location.assign(api.contentUrl(first.path));
        return;
      }
      try {
        saveBlob(await api.archive(items.map((item) => item.path)), "Nexus Cloud.zip");
      } catch (failure) {
        toast.show({ variant: "error", title: "Nie pobrano archiwum", description: messageOf(failure) });
      }
    },
    [api, toast],
  );

  return { createFolder, rename, remove, download };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
