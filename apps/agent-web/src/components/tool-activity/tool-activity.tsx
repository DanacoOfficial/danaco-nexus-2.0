// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/agent-web/src/components/tool-activity/tool-activity.tsx
// Responsibility:   Implements tool-activity.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl

import { IconStatusError, IconStatusSuccess, IconStop, IconTool } from "@nexus/design-icons/react";
import type { ToolActivity as Activity } from "../../state/live-turn.ts";
import "./tool-activity.css";

/** Interfejs opisuje właściwości listy wywołań narzędzi w odpowiedzi agenta. */
export interface ToolActivityProps {
  tools: Activity[];
}

const STATUS_LABEL: Readonly<Record<Activity["status"], string>> = {
  running: "w toku",
  ok: "gotowe",
  error: "błąd",
  cancelled: "przerwane",
};

function statusIcon(status: Activity["status"]) {
  if (status === "ok") return <IconStatusSuccess size={16} />;
  if (status === "error") return <IconStatusError size={16} />;
  if (status === "cancelled") return <IconStop size={16} />;
  return <IconTool size={16} />;
}

/** Komponent pokazuje narzędzia użyte przez agenta w odpowiedzi: nazwę, stan i krótkie podsumowanie. */
export function ToolActivity({ tools }: ToolActivityProps) {
  if (tools.length === 0) return null;
  return (
    <ul className="tool-activity" aria-label="Działania agenta">
      {tools.map((tool) => (
        <li key={tool.id} className="tool-activity-item" data-status={tool.status}>
          <span className="tool-activity-icon" aria-hidden="true">
            {statusIcon(tool.status)}
          </span>
          <span className="tool-activity-name">{tool.name}</span>
          <span className="tool-activity-status">{STATUS_LABEL[tool.status]}</span>
          {tool.summary !== "" && <span className="tool-activity-summary">{tool.summary}</span>}
        </li>
      ))}
    </ul>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
