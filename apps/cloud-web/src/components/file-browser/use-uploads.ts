// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/cloud-web/src/components/file-browser/use-uploads.ts
// Responsibility:   Implements use-uploads.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useCallback, useRef, useState } from "react";
import type { CloudApi } from "../../api/client.ts";
import { messageOf } from "../../api/problem.ts";
import { joinPath } from "../../format.ts";
import type { UploadEntry } from "../upload-queue/upload-queue.tsx";

/** Interfejs opisuje kolejkę przesyłania i funkcję dodającą pliki. */
export interface UploadsState {
  entries: UploadEntry[];
  send: (files: readonly File[], folder: string) => Promise<void>;
}

/** Hak przesyła pliki po kolei do wskazanego folderu i śledzi postęp każdego pliku. */
export function useUploads(api: CloudApi, onFinished: () => void): UploadsState {
  const [entries, setEntries] = useState<UploadEntry[]>([]);
  const counter = useRef(0);

  const patch = useCallback((id: string, change: Partial<UploadEntry>) => {
    setEntries((current) => current.map((entry) => (entry.id === id ? { ...entry, ...change } : entry)));
  }, []);

  const send = useCallback(
    async (files: readonly File[], folder: string) => {
      const queued = files.map((file) => {
        counter.current += 1;
        return { file, entry: { id: `upload-${counter.current}`, name: file.name, size: file.size, sent: 0, status: "pending" as const } };
      });
      setEntries((current) => [...current.filter((entry) => entry.status !== "done"), ...queued.map((item) => item.entry)]);
      for (const { file, entry } of queued) {
        patch(entry.id, { status: "sending" });
        try {
          await api.upload(joinPath(folder, file.name), file, (sent) => {
            patch(entry.id, { sent });
          });
          patch(entry.id, { status: "done", sent: file.size });
        } catch (failure) {
          patch(entry.id, { status: "failed", error: messageOf(failure) });
        }
      }
      onFinished();
    },
    [api, onFinished, patch],
  );

  return { entries, send };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
