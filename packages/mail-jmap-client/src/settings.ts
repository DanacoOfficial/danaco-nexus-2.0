// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/src/settings.ts
// Responsibility:   Implements settings.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { JmapClient } from './client.ts';
import { FolderDocuments } from './folder-documents.ts';
import { CAPABILITIES, type Id } from './types.ts';

/** A coloured category (label) the user attaches to messages; messages carry it as a JMAP keyword. */
export interface Category {
  /** Lower-case letters and digits; part of the keyword, never shown. */
  id: string;
  name: string;
  /** Key of the palette in `@nexus/mail-domain`. */
  color: string;
}

export type Density = 'comfortable' | 'compact';
export type ReadingPane = 'right' | 'bottom' | 'off';
export type LanguageChoice = 'auto' | 'pl' | 'en';
export type ReceiptPolicy = 'ask' | 'always' | 'never';

/** Per-user preferences, stored once in the account so every client shows the same. */
export interface UserSettings {
  categories: Category[];
  /** Seconds a sent message waits so "Undo" can cancel it; 0 sends at once. */
  undoSeconds: number;
  density: Density;
  readingPane: ReadingPane;
  language: LanguageChoice;
  /** Action id to key sequence; only the actions the user changed. */
  shortcuts: Record<string, string>;
  /** Show a folder as conversations (one row per thread). */
  conversations: boolean;
  receiptPolicy: ReceiptPolicy;
  /** Address that gets phishing reports; empty disables the report message. */
  phishingReportAddress: string;
  defaultIdentityId: Id | null;
  /** Calendars from the web that are shown next to the person's own, read only. */
  calendarFeeds: CalendarFeed[];
  /** Calendars that serve as task lists; they are not listed in the calendar module. */
  taskLists: Id[];
  /** 0 for Sunday, 1 for Monday. */
  weekStartsOn: 0 | 1;
  /** IANA zone shown on the calendar; empty means the zone of the device. */
  timeZone: string;
  /** Minutes before an event at which a new event reminds; null means no default reminder. */
  defaultReminderMinutes: number | null;
}

export interface CalendarFeed {
  id: string;
  name: string;
  url: string;
  color: string;
}

export const DEFAULT_SETTINGS: UserSettings = {
  categories: [],
  undoSeconds: 10,
  density: 'comfortable',
  readingPane: 'right',
  language: 'auto',
  shortcuts: {},
  conversations: true,
  receiptPolicy: 'ask',
  phishingReportAddress: '',
  defaultIdentityId: null,
  calendarFeeds: [],
  taskLists: [],
  weekStartsOn: 1,
  timeZone: '',
  defaultReminderMinutes: 15,
};

export const MAX_UNDO_SECONDS = 60;

function record(value: unknown): Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function oneOf<T extends string>(value: unknown, allowed: readonly T[], fallback: T): T {
  return allowed.includes(value as T) ? (value as T) : fallback;
}

/** Reads stored settings; anything missing or malformed falls back to the default for that field. */
export function parseSettings(input: unknown): UserSettings {
  const data = record(input);
  const categories = Array.isArray(data['categories']) ? (data['categories'] as unknown[]) : [];
  const undo = data['undoSeconds'];
  const shortcuts = Object.entries(record(data['shortcuts'])).filter(
    (entry): entry is [string, string] => typeof entry[1] === 'string',
  );
  return {
    categories: categories.flatMap((entry) => {
      const category = record(entry);
      const { id, name, color } = category;
      return typeof id === 'string' && /^[a-z0-9]{1,24}$/.test(id) && typeof name === 'string' && name !== ''
        ? [{ id, name, color: typeof color === 'string' ? color : 'gray' }]
        : [];
    }),
    undoSeconds:
      typeof undo === 'number' && Number.isFinite(undo)
        ? Math.min(MAX_UNDO_SECONDS, Math.max(0, Math.round(undo)))
        : DEFAULT_SETTINGS.undoSeconds,
    density: oneOf(data['density'], ['comfortable', 'compact'], DEFAULT_SETTINGS.density),
    readingPane: oneOf(data['readingPane'], ['right', 'bottom', 'off'], DEFAULT_SETTINGS.readingPane),
    language: oneOf(data['language'], ['auto', 'pl', 'en'], DEFAULT_SETTINGS.language),
    shortcuts: Object.fromEntries(shortcuts),
    conversations: typeof data['conversations'] === 'boolean' ? data['conversations'] : true,
    receiptPolicy: oneOf(data['receiptPolicy'], ['ask', 'always', 'never'], DEFAULT_SETTINGS.receiptPolicy),
    phishingReportAddress:
      typeof data['phishingReportAddress'] === 'string' ? data['phishingReportAddress'] : '',
    defaultIdentityId: typeof data['defaultIdentityId'] === 'string' ? data['defaultIdentityId'] : null,
    calendarFeeds: Array.isArray(data['calendarFeeds'])
      ? (data['calendarFeeds'] as unknown[]).flatMap((entry) => {
          const feed = record(entry);
          return typeof feed['id'] === 'string' &&
            typeof feed['url'] === 'string' &&
            /^https?:\/\//i.test(feed['url'])
            ? [
                {
                  id: feed['id'],
                  name: typeof feed['name'] === 'string' ? feed['name'] : feed['url'],
                  url: feed['url'],
                  color: typeof feed['color'] === 'string' ? feed['color'] : 'gray',
                },
              ]
            : [];
        })
      : [],
    taskLists: Array.isArray(data['taskLists'])
      ? (data['taskLists'] as unknown[]).filter((id): id is string => typeof id === 'string')
      : [],
    weekStartsOn: data['weekStartsOn'] === 0 ? 0 : 1,
    timeZone: typeof data['timeZone'] === 'string' ? data['timeZone'] : '',
    defaultReminderMinutes:
      data['defaultReminderMinutes'] === null
        ? null
        : typeof data['defaultReminderMinutes'] === 'number' && data['defaultReminderMinutes'] >= 0
          ? Math.round(data['defaultReminderMinutes'])
          : DEFAULT_SETTINGS.defaultReminderMinutes,
  };
}

/** Folder holding the settings document (hidden from the folder list by the clients). */
export const SETTINGS_MAILBOX = 'Nexus Mail settings';
const SETTINGS_DOCUMENT = 'settings';

/** Settings stored as one message of the account; a save merges into the latest stored version. */
export class SettingsApi {
  private readonly documents: FolderDocuments;
  private stored: { id: Id; settings: UserSettings } | null = null;

  constructor(client: JmapClient, accountId: Id) {
    this.documents = new FolderDocuments(client, accountId, SETTINGS_MAILBOX);
  }

  static async open(client: JmapClient): Promise<SettingsApi> {
    return new SettingsApi(client, await client.accountId(CAPABILITIES.mail));
  }

  async load(): Promise<UserSettings> {
    const found = (await this.documents.list(5)).find((document) => document.name === SETTINGS_DOCUMENT);
    if (!found) {
      this.stored = null;
      return DEFAULT_SETTINGS;
    }
    let parsed: unknown;
    try {
      parsed = JSON.parse(found.text);
    } catch {
      parsed = null;
    }
    const settings = parseSettings(parsed);
    this.stored = { id: found.id, settings };
    return settings;
  }

  /** Applies a change on top of the latest stored settings (not on a possibly outdated copy) and saves. */
  async update(change: Partial<UserSettings>): Promise<UserSettings> {
    const current = await this.load();
    const next = parseSettings({ ...current, ...change });
    const id = await this.documents.save(
      { name: SETTINGS_DOCUMENT, text: JSON.stringify(next) },
      this.stored?.id,
    );
    this.stored = { id, settings: next };
    return next;
  }
}

/** A message template: a name, and the text and HTML inserted into a new message. */
export interface MailTemplate {
  id: Id;
  name: string;
  text: string;
  html: string | null;
}

export const TEMPLATES_MAILBOX = 'Templates';

/** Templates stored as messages of a hidden folder, as the zlecenie prescribes for drafts-like content. */
export class TemplatesApi {
  private readonly documents: FolderDocuments;

  constructor(client: JmapClient, accountId: Id) {
    this.documents = new FolderDocuments(client, accountId, TEMPLATES_MAILBOX);
  }

  static async open(client: JmapClient): Promise<TemplatesApi> {
    return new TemplatesApi(client, await client.accountId(CAPABILITIES.mail));
  }

  async list(): Promise<MailTemplate[]> {
    const documents = await this.documents.list();
    return documents
      .map((document) => ({ id: document.id, name: document.name, text: document.text, html: document.html }))
      .sort((a, b) => a.name.localeCompare(b.name));
  }

  save(template: { name: string; text: string; html: string | null }, replaces?: Id): Promise<Id> {
    return this.documents.save(template, replaces);
  }

  remove(id: Id): Promise<void> {
    return this.documents.remove(id);
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
