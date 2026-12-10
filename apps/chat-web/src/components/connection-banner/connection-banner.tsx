// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/components/connection-banner/connection-banner.tsx
// Responsibility:   Implements connection-banner.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { connectionMessage } from "../../connection-status.ts";
import type { LiveStatus } from "../../live/live-hub.ts";
import "./connection-banner.css";

/** Interfejs opisuje właściwości paska stanu połączenia. */
export interface ConnectionBannerProps {
  status: LiveStatus;
}

/** Komponent pokazuje pasek nad treścią, gdy połączenie z brokerem nie działa. */
export function ConnectionBanner({ status }: ConnectionBannerProps) {
  const message = connectionMessage(status);
  return (
    <p className="connection-banner" role="status" data-visible={message === undefined ? "false" : "true"}>
      {message ?? ""}
    </p>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
