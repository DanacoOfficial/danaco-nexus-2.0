// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/cloud-web/src/components/share-dialog/use-shares.ts
// Responsibility:   Implements use-shares.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useCallback, useEffect, useState } from "react";
import type { CloudApi } from "../../api/client.ts";
import { messageOf } from "../../api/problem.ts";
import type { ShareDraft, ShareItem } from "../../api/types.ts";

/** Interfejs opisuje stan linków udostępnienia jednego elementu. */
export interface SharesState {
  shares: ShareItem[];
  error: string | undefined;
  setError: (error: string | undefined) => void;
  create: (draft: ShareDraft) => Promise<boolean>;
  remove: (share: ShareItem) => void;
}

/** Hak wczytuje linki udostępnienia ścieżki i udostępnia operacje utworzenia i usunięcia linku. */
export function useShares(api: CloudApi, path: string | undefined): SharesState {
  const [shares, setShares] = useState<ShareItem[]>([]);
  const [error, setError] = useState<string | undefined>(undefined);

  useEffect(() => {
    if (path === undefined) return;
    let active = true;
    setShares([]);
    setError(undefined);
    api.shares(path).then(
      (found) => {
        if (active) setShares(found);
      },
      (failure: unknown) => {
        if (active) setError(messageOf(failure));
      },
    );
    return () => {
      active = false;
    };
  }, [api, path]);

  const create = useCallback(
    async (draft: ShareDraft) => {
      try {
        const created = await api.createShare(draft);
        setShares((current) => [...current, created]);
        setError(undefined);
        return true;
      } catch (failure) {
        setError(messageOf(failure));
        return false;
      }
    },
    [api],
  );

  const remove = useCallback(
    (share: ShareItem) => {
      api.deleteShare(share.share_id).then(
        () => {
          setShares((current) => current.filter((entry) => entry.share_id !== share.share_id));
        },
        (failure: unknown) => {
          setError(messageOf(failure));
        },
      );
    },
    [api],
  );

  return { shares, error, setError, create, remove };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
