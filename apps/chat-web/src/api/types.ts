// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/api/types.ts
// Responsibility:   Implements types.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl

/** Typ opisuje rolę członka rozmowy grupowej. */
export type Role = "owner" | "admin" | "member";

/** Typ opisuje poziom powiadomień członka rozmowy. */
export type NotifyLevel = "all" | "mentions" | "none";

/** Interfejs opisuje podgląd ostatniej widocznej wiadomości rozmowy (do 140 znaków treści). */
export interface LastMessage {
  sender_id: string;
  kind: string;
  preview: string;
  deleted: boolean;
}

/** Interfejs opisuje rozmowę na liście i w szczegółach (`ConversationItem` API). */
export interface Conversation {
  id: string;
  kind: "direct" | "group";
  title: string | null;
  role: Role;
  state: "active" | "request";
  member_ids: string[];
  last_seq: number;
  last_read_seq: number;
  unread_count: number;
  last_message_at: string | null;
  muted_until: string | null;
  notify_level: NotifyLevel;
  archived: boolean;
  closed: boolean;
  last_message?: LastMessage | null;
}

/** Interfejs opisuje stronę listy rozmów. */
export interface ConversationPage {
  items: Conversation[];
  next_cursor: string | null;
}

/** Interfejs opisuje członka rozmowy. */
export interface Member {
  user_id: string;
  role: Role;
  state: "active" | "request";
  joined_at: string;
}

/** Interfejs opisuje wiadomość; usunięta wiadomość ma pustą treść i `deleted_at`. */
export interface Message {
  id: string;
  conversation_id: string;
  seq: number;
  sender_id: string;
  client_msg_id: string;
  kind: string;
  body: string;
  reply_to_id: string | null;
  mentions: string[];
  created_at: string;
  edited_at: string | null;
  deleted_at: string | null;
}

/** Interfejs opisuje stronę historii wiadomości. */
export interface MessagePage {
  items: Message[];
}

/** Interfejs opisuje ustawienia prywatności konta w czacie. */
export interface ChatSettings {
  read_receipts: boolean;
  presence_visible: boolean;
  last_seen_visible: boolean;
  who_can_message: "contacts_and_requests" | "contacts_only";
}

/** Interfejs opisuje blokadę konta. */
export interface BlockItem {
  user_id: string;
  created_at: string;
}

/** Typ opisuje powód zgłoszenia nadużycia. */
export type ReportReason = "spam" | "harassment" | "illegal" | "other";

/** Interfejs opisuje zgłoszenie nadużycia wysyłane przez użytkownika. */
export interface ReportDraft {
  conversation_id: string;
  message_ids: string[];
  reported_user_id?: string;
  reason: ReportReason;
  comment?: string;
}

/** Interfejs opisuje konto znalezione po dokładnym adresie. */
export interface LookupResult {
  sub: string;
  display_name: string;
}

/** Interfejs opisuje zalogowanego użytkownika (`/me` BFF). */
export interface Me {
  sub: string;
  name: string;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
