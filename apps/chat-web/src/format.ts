// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/format.ts
// Responsibility:   Implements format.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { Conversation } from "./api/types.ts";

const TIME = new Intl.DateTimeFormat("pl-PL", { hour: "2-digit", minute: "2-digit" });
const DAY = new Intl.DateTimeFormat("pl-PL", { day: "numeric", month: "short" });
const FULL = new Intl.DateTimeFormat("pl-PL", { dateStyle: "long", timeStyle: "short" });

/** Funkcja zwraca godzinę dla dzisiejszej daty, a dla starszych dzień i miesiąc. */
export function shortTime(iso: string | null, now: Date = new Date()): string {
  if (iso === null) return "";
  const date = new Date(iso);
  return date.toDateString() === now.toDateString() ? TIME.format(date) : DAY.format(date);
}

/** Funkcja zwraca pełną datę i godzinę do podpowiedzi. */
export function fullTime(iso: string): string {
  return FULL.format(new Date(iso));
}

/** Funkcja zwraca godzinę wiadomości. */
export function messageTime(iso: string): string {
  return TIME.format(new Date(iso));
}

/** Funkcja zwraca etykietę konta: „Ty” dla zalogowanego, znaną nazwę albo skrót identyfikatora. */
export function personLabel(sub: string, me: string | undefined, names: ReadonlyMap<string, string>): string {
  if (sub === me) return "Ty";
  return names.get(sub) ?? `Osoba ${sub.slice(0, 8)}`;
}

/** Funkcja zwraca tytuł rozmowy: nazwę grupy albo etykietę rozmówcy. */
export function conversationTitle(
  conversation: Conversation,
  me: string | undefined,
  names: ReadonlyMap<string, string>,
): string {
  if (conversation.kind === "group") return conversation.title ?? "Grupa bez nazwy";
  const other = conversation.member_ids.find((sub) => sub !== me);
  return other === undefined ? "Notatki" : personLabel(other, me, names);
}

function previewBody(conversation: Conversation): string {
  const last = conversation.last_message;
  if (last === undefined || last === null) return "Brak wiadomości";
  if (last.deleted) return "Wiadomość usunięta";
  if (last.kind === "attachment" && last.preview === "") return "Załącznik";
  return last.preview.replace(/\s+/g, " ");
}

/** Funkcja zwraca podgląd ostatniej wiadomości z nadawcą: „Ty: …”, w grupie imię nadawcy. */
export function previewText(conversation: Conversation, me: string | undefined, names: ReadonlyMap<string, string>): string {
  const body = previewBody(conversation);
  const sender = conversation.last_message?.sender_id;
  if (sender === undefined || conversation.last_message?.deleted === true) return body;
  if (sender === me) return `Ty: ${body}`;
  if (conversation.kind === "group") return `${personLabel(sender, me, names).split(" ")[0] ?? ""}: ${body}`;
  return body;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
