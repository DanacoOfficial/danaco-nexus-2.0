// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/cloud-web/src/components/upload-queue/upload-queue.tsx
// Responsibility:   Implements upload-queue.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { Progress } from "@nexus/design-react";
import { formatBytes } from "../../format.ts";
import "./upload-queue.css";

/** Typ wyznacza stan pozycji kolejki przesyłania. */
export type UploadStatus = "pending" | "sending" | "done" | "failed";

/** Interfejs opisuje jeden plik w kolejce przesyłania. */
export interface UploadEntry {
  id: string;
  name: string;
  size: number;
  sent: number;
  status: UploadStatus;
  error?: string;
}

/** Interfejs opisuje właściwości kolejki przesyłania. */
export interface UploadQueueProps {
  entries: readonly UploadEntry[];
}

const STATUS_LABEL: Readonly<Record<UploadStatus, string>> = {
  pending: "Oczekuje",
  sending: "Przesyłanie",
  done: "Przesłano",
  failed: "Błąd",
};

/** Komponent pokazuje postęp przesyłania plików do bieżącego folderu. */
export function UploadQueue({ entries }: UploadQueueProps) {
  if (entries.length === 0) return null;
  return (
    <section className="upload-queue" aria-label="Przesyłanie plików" aria-live="polite">
      <ul className="upload-queue-list">
        {entries.map((entry) => {
          const share = entry.size === 0 ? 1 : Math.min(1, entry.sent / entry.size);
          return (
            <li key={entry.id} className="upload-queue-item" data-status={entry.status}>
              <span className="upload-queue-name">{entry.name}</span>
              <span className="upload-queue-state">
                {entry.status === "failed" ? (entry.error ?? STATUS_LABEL.failed) : STATUS_LABEL[entry.status]}
                {" · "}
                {formatBytes(entry.size)}
              </span>
              {entry.status !== "failed" && (
                <Progress
                  value={share}
                  tone={entry.status === "done" ? "success" : "default"}
                  valueText={`${entry.name}: ${Math.round(share * 100)}%`}
                />
              )}
            </li>
          );
        })}
      </ul>
    </section>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
