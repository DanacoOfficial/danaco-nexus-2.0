// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/cloud-web/src/components/trash-view/use-trash.ts
// Responsibility:   Implements use-trash.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useCallback, useEffect, useState } from "react";
import { useToast } from "@nexus/design-react";
import type { CloudApi } from "../../api/client.ts";
import { messageOf } from "../../api/problem.ts";
import type { TrashEntry } from "../../api/types.ts";

/** Interfejs opisuje stan kosza i operacje na jego elementach. */
export interface TrashState {
  items: TrashEntry[];
  loading: boolean;
  error: string | undefined;
  reload: () => void;
  restore: (entry: TrashEntry) => void;
  purge: (entry: TrashEntry) => Promise<void>;
  empty: () => Promise<void>;
}

/** Hak wczytuje zawartość kosza i udostępnia przywracanie oraz trwałe usuwanie elementów. */
export function useTrash(api: CloudApi, onChanged: () => void): TrashState {
  const toast = useToast();
  const [items, setItems] = useState<TrashEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | undefined>(undefined);
  const [version, setVersion] = useState(0);
  const reload = useCallback(() => setVersion((current) => current + 1), []);

  useEffect(() => {
    let active = true;
    setLoading(true);
    api.trash().then(
      (page) => {
        if (active) setItems(page.items);
        if (active) setError(undefined);
        if (active) setLoading(false);
      },
      (failure: unknown) => {
        if (active) setError(messageOf(failure));
        if (active) setLoading(false);
      },
    );
    return () => {
      active = false;
    };
  }, [api, version]);

  const run = useCallback(
    async (work: Promise<unknown>, done: string) => {
      try {
        await work;
        toast.show({ variant: "success", title: done });
      } catch (failure) {
        toast.show({ variant: "error", title: "Operacja nie powiodła się", description: messageOf(failure) });
      }
      reload();
      onChanged();
    },
    [toast, reload, onChanged],
  );

  return {
    items,
    loading,
    error,
    reload,
    restore: (entry) => void run(api.restore(entry.item_id), `Przywrócono „${entry.name}”`),
    purge: (entry) => run(api.purge(entry.item_id), `Usunięto trwale „${entry.name}”`),
    empty: () => run(api.emptyTrash(), "Opróżniono kosz"),
  };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
