// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/agent-web/src/api/types.ts
// Responsibility:   Implements types.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl

/** Interfejs opisuje rozmowę na liście (`GET /conversations`). */
export interface Conversation {
  id: string;
  title: string;
  updated_at: string;
  /** Pole mówi, czy w rozmowie trwa przebieg. */
  active: boolean;
  incognito: boolean;
}

/** Interfejs opisuje wypowiedź z historii (`GET /conversations/{id}/messages`). */
export interface HistoryItem {
  id: number;
  role: "user" | "assistant";
  run_id: string | null;
  text: string;
  file_refs: string[];
  created_at: string;
}

/** Interfejs opisuje stronę historii z kursorem starszej strony. */
export interface HistoryPage {
  items: HistoryItem[];
  next_before_id: number | null;
}

/** Interfejs opisuje szczegóły rozmowy z trwającym przebiegiem (`GET /conversations/{id}`). */
export interface ConversationDetail {
  id: string;
  title: string;
  incognito: boolean;
  active_run: { id: string; status: string } | null;
}

/** Interfejs opisuje odpowiedź na wysyłkę (`POST /runs`). */
export interface RunAccepted {
  run_id: string;
  conversation_id: string;
  status: string;
  appended: boolean;
  replayed: boolean;
}

/** Typ wymienia statusy przebiegu widoczne w interfejsie. */
export type RunStatus = "queued" | "running" | "done" | "failed" | "cancelled";

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
