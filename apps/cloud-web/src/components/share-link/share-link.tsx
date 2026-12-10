// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/cloud-web/src/components/share-link/share-link.tsx
// Responsibility:   Implements share-link.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useState } from "react";
import { Button } from "@nexus/design-react";
import type { ShareItem } from "../../api/types.ts";
import "./share-link.css";

/** Interfejs opisuje właściwości pozycji linku udostępnienia. */
export interface ShareLinkProps {
  share: ShareItem;
  onDelete: (share: ShareItem) => void;
}

function describe(share: ShareItem): string {
  const parts = [share.permission === "edit" ? "Odczyt i zmiany" : "Tylko odczyt"];
  if (share.has_password) parts.push("hasło");
  if (share.expires_on !== null) parts.push(`ważny do ${share.expires_on}`);
  return parts.join(" · ");
}

/** Komponent pokazuje jeden link udostępnienia z przyciskami kopiowania i usunięcia. */
export function ShareLink({ share, onDelete }: ShareLinkProps) {
  const [copied, setCopied] = useState(false);
  return (
    <li className="share-link">
      <span className="share-link-url">{share.url}</span>
      <span className="share-link-meta">{describe(share)}</span>
      <span className="share-link-actions">
        <Button
          size="sm"
          variant="secondary"
          onClick={() => {
            void navigator.clipboard.writeText(share.url).then(() => {
              setCopied(true);
            });
          }}
        >
          {copied ? "Skopiowano" : "Kopiuj link"}
        </Button>
        <Button
          size="sm"
          variant="ghost"
          onClick={() => {
            onDelete(share);
          }}
        >
          Usuń link
        </Button>
      </span>
    </li>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
