// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/agent-web/src/components/agent-message/agent-message.tsx
// Responsibility:   Implements agent-message.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl

import type { ReactNode } from "react";
import "./agent-message.css";

/** Interfejs opisuje właściwości jednej wypowiedzi w rozmowie z agentem. */
export interface AgentMessageProps {
  role: "user" | "assistant";
  text: string;
  /** Pole zawiera czas wypowiedzi w formacie ISO; brak oznacza odpowiedź w toku. */
  createdAt?: string;
  /** Pole zawiera dodatkową treść pod tekstem (aktywność narzędzi, stan, błąd). */
  footer?: ReactNode;
}

const TIME = new Intl.DateTimeFormat("pl-PL", { hour: "2-digit", minute: "2-digit" });

/** Komponent pokazuje wypowiedź użytkownika albo agenta; akapity oddziela pusty wiersz. */
export function AgentMessage({ role, text, createdAt, footer }: AgentMessageProps) {
  const paragraphs = text.split(/\n{2,}/).filter((part) => part.trim() !== "");
  return (
    <article className="agent-message" data-role={role} aria-label={role === "user" ? "Twoje polecenie" : "Odpowiedź agenta"}>
      <div className="agent-message-bubble">
        {paragraphs.map((paragraph, index) => (
          <p key={index} className="agent-message-paragraph">
            {paragraph}
          </p>
        ))}
        {footer}
      </div>
      {createdAt !== undefined && (
        <time className="agent-message-time" dateTime={createdAt}>
          {TIME.format(new Date(createdAt))}
        </time>
      )}
    </article>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
