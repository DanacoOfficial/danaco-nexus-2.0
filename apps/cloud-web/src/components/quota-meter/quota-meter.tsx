// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/cloud-web/src/components/quota-meter/quota-meter.tsx
// Responsibility:   Implements quota-meter.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { Progress } from "@nexus/design-react";
import type { Quota } from "../../api/types.ts";
import { formatBytes } from "../../format.ts";
import "./quota-meter.css";

const SOURCE_LABELS: Readonly<Record<string, string>> = {
  files: "Pliki",
  photos: "Zdjęcia",
  chat: "Czat",
  wallet: "Portfel",
  mail_exports: "Poczta",
  profile_backups: "Kopie zapasowe",
  trash: "Kosz",
  versions: "Wersje",
};

/** Interfejs opisuje właściwości licznika miejsca. */
export interface QuotaMeterProps {
  quota: Quota | undefined;
}

/** Komponent pokazuje zajętość miejsca konta i podział według źródeł. */
export function QuotaMeter({ quota }: QuotaMeterProps) {
  if (quota === undefined) {
    return <section className="quota-meter" aria-label="Miejsce na dysku" aria-busy="true" />;
  }
  const limit = quota.allowance_bytes;
  const share = limit !== null && limit > 0 ? Math.min(1, quota.used_bytes / limit) : undefined;
  const summary =
    limit === null
      ? `Zajęte: ${formatBytes(quota.used_bytes)}`
      : `${formatBytes(quota.used_bytes)} z ${formatBytes(limit)}`;
  const sources = Object.entries(quota.used_by_source).filter(([, bytes]) => bytes > 0);
  return (
    <section className="quota-meter" aria-label="Miejsce na dysku">
      <p className="quota-meter-summary">{summary}</p>
      {share !== undefined && (
        <Progress value={share} tone={share >= 0.9 ? "danger" : "default"} valueText={summary} />
      )}
      {sources.length > 0 && (
        <dl className="quota-meter-sources">
          {sources.map(([source, bytes]) => (
            <div key={source} className="quota-meter-source">
              <dt>{SOURCE_LABELS[source] ?? source}</dt>
              <dd>{formatBytes(bytes)}</dd>
            </div>
          ))}
        </dl>
      )}
    </section>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
