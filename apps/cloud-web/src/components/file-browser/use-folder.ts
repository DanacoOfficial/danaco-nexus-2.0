// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/cloud-web/src/components/file-browser/use-folder.ts
// Responsibility:   Implements use-folder.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useCallback, useEffect, useState } from "react";
import type { CloudApi } from "../../api/client.ts";
import { messageOf } from "../../api/problem.ts";
import type { FileItem } from "../../api/types.ts";

/** Interfejs opisuje stan zawartości wczytanego folderu. */
export interface FolderState {
  items: FileItem[];
  loading: boolean;
  error: string | undefined;
  hasMore: boolean;
  loadMore: () => void;
  reload: () => void;
}

function sortItems(items: FileItem[]): FileItem[] {
  return [...items].sort((left, right) => {
    if (left.type !== right.type) return left.type === "folder" ? -1 : 1;
    return left.name.localeCompare(right.name, "pl");
  });
}

/** Hak wczytuje zawartość folderu stronami i odświeża ją po zmianie ścieżki albo na żądanie. */
export function useFolder(api: CloudApi, path: string): FolderState {
  const [items, setItems] = useState<FileItem[]>([]);
  const [cursor, setCursor] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | undefined>(undefined);
  const [version, setVersion] = useState(0);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(undefined);
    api.listFolder(path).then(
      (page) => {
        if (!active) return;
        setItems(sortItems(page.items));
        setCursor(page.next_cursor);
        setLoading(false);
      },
      (failure: unknown) => {
        if (!active) return;
        setItems([]);
        setError(messageOf(failure));
        setLoading(false);
      },
    );
    return () => {
      active = false;
    };
  }, [api, path, version]);

  const loadMore = useCallback(() => {
    if (cursor === null) return;
    api.listFolder(path, cursor).then(
      (page) => {
        setItems((current) => sortItems([...current, ...page.items]));
        setCursor(page.next_cursor);
      },
      (failure: unknown) => {
        setError(messageOf(failure));
      },
    );
  }, [api, path, cursor]);

  const reload = useCallback(() => {
    setVersion((current) => current + 1);
  }, []);

  return { items, loading, error, hasMore: cursor !== null, loadMore, reload };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
