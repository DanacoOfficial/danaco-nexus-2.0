// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/src/calendars.ts
// Responsibility:   Implements calendars.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { JmapClient } from './client.ts';
import {
  CAPABILITIES,
  type ChangesResponse,
  type GetResponse,
  type Id,
  type QueryResponse,
  type SetError,
  type SetResponse,
} from './types.ts';

export type CalendarRight =
  | 'mayReadFreeBusy'
  | 'mayReadItems'
  | 'mayWriteAll'
  | 'mayWriteOwn'
  | 'mayUpdatePrivate'
  | 'mayRSVP'
  | 'mayAdmin'
  | 'mayDelete';

export type CalendarRights = Partial<Record<CalendarRight, boolean>>;

/** JMAP for Calendars calendar. */
export interface Calendar {
  id: Id;
  name: string;
  description?: string | null;
  color?: string | null;
  isDefault?: boolean;
  isSubscribed: boolean;
  isVisible?: boolean;
  sortOrder: number;
  timeZone?: string | null;
  includeInAvailability?: 'all' | 'attending' | 'none';
  shareWith?: Record<Id, CalendarRights> | null;
  myRights?: CalendarRights | null;
}

export type CalendarInput = Partial<Omit<Calendar, 'id'>> & { name: string };

export type ParticipationStatus = 'needs-action' | 'accepted' | 'declined' | 'tentative' | 'delegated';

export interface Participant {
  '@type'?: 'Participant';
  name?: string;
  kind?: 'individual' | 'group' | 'location' | 'resource';
  calendarAddress: string;
  roles?: Record<string, true>;
  participationStatus?: ParticipationStatus;
  participationComment?: string;
  expectReply?: boolean;
}

export type Weekday = 'mo' | 'tu' | 'we' | 'th' | 'fr' | 'sa' | 'su';

export interface NthWeekday {
  '@type'?: 'NDay';
  day: Weekday;
  /** 2 is the second such weekday of the month, -1 the last one. */
  nthOfPeriod?: number;
}

/** Recurrence rule of JSCalendar (RFC 8984) in the single-rule form Stalwart accepts. */
export interface RecurrenceRule {
  '@type'?: 'RecurrenceRule';
  frequency: 'daily' | 'weekly' | 'monthly' | 'yearly';
  interval?: number;
  count?: number;
  /** Local date-time in the event's time zone, or UTC with a trailing Z. */
  until?: string;
  byDay?: NthWeekday[];
  byMonthDay?: number[];
  byMonth?: string[];
  bySetPosition?: number[];
  firstDayOfWeek?: Weekday;
}

export type OccurrenceOverride = Partial<EventInput> & { excluded?: boolean };

export interface EventAlert {
  '@type'?: 'Alert';
  trigger:
    | { '@type'?: 'OffsetTrigger'; offset: string; relativeTo?: 'start' | 'end' }
    | { '@type'?: 'AbsoluteTrigger'; when: string };
  action?: 'display' | 'email';
  acknowledged?: string;
}

export interface VirtualLocation {
  '@type'?: 'VirtualLocation';
  name?: string;
  uri: string;
}

/** The parts of a JSCalendar event or task (RFC 8984) Nexus clients read and write. */
export interface CalendarEvent {
  id: Id;
  calendarIds: Record<Id, true>;
  '@type'?: 'Event' | 'Task';
  title: string;
  description?: string;
  /** Local date-time in `timeZone`, or floating when that is null. */
  start?: string;
  timeZone?: string | null;
  /** ISO 8601 duration, for example `PT1H`. */
  duration?: string;
  showWithoutTime?: boolean;
  locations?: Record<string, { name?: string; '@type'?: 'Location' }> | null;
  virtualLocations?: Record<string, VirtualLocation> | null;
  /**
   * JSCalendar 2.0 participants, addressed by `calendarAddress` (`mailto:…`) — Stalwart ignores the
   * RFC 8984 `sendTo`/`email` form and then sends no invitations.
   */
  participants?: Record<string, Participant> | null;
  /** The organizer's `calendarAddress`; with participants, the server schedules the event. */
  organizerCalendarAddress?: string;
  /**
   * Stalwart implements JSCalendar 2.0 (JMAP for Calendars): a single `recurrenceRule`, not the
   * `recurrenceRules` array of RFC 8984, which it rejects as an invalid property.
   */
  recurrenceRule?: RecurrenceRule | null;
  recurrenceOverrides?: Record<string, OccurrenceOverride> | null;
  alerts?: Record<string, EventAlert> | null;
  freeBusyStatus?: 'free' | 'busy';
  privacy?: 'public' | 'private' | 'secret';
  status?: 'confirmed' | 'cancelled' | 'tentative';
  priority?: number;
  categories?: Record<string, true> | null;
  color?: string | null;
  sequence?: number;
  created?: string;
  updated?: string;
  /** Tasks (`@type: Task`): local due date-time in `timeZone`. */
  due?: string;
  progress?: 'needs-action' | 'in-process' | 'completed' | 'failed' | 'cancelled';
  percentComplete?: number;
  relatedTo?: Record<string, { '@type'?: 'Relation'; relation: Record<string, true> }> | null;
  /** Set on occurrences returned by a query with `expandRecurrences`. */
  recurrenceId?: string;
  uid?: string;
}

export type EventInput = Omit<CalendarEvent, 'id'>;

export interface BusyPeriod {
  utcStart: string;
  utcEnd: string;
  busyStatus: 'confirmed' | 'tentative' | 'unavailable';
}

export interface EventChangeSet {
  create?: Record<string, EventInput>;
  update?: Record<Id, Record<string, unknown>>;
  destroy?: Id[];
}

export interface CalendarChangeSet {
  create?: Record<string, CalendarInput>;
  update?: Record<Id, Record<string, unknown>>;
  destroy?: Id[];
}

export interface SetOutcome {
  created: Record<string, Id>;
  failures: Record<string, SetError>;
}

const USING = [CAPABILITIES.core, CAPABILITIES.calendars];
const SCAN_LIMIT = 5000;

function firstFailure(failure: SetError | undefined): void {
  if (failure) throw new Error(failure.description ?? failure.type);
}

function outcomeOf<T>(response: SetResponse<T>): SetOutcome {
  return {
    created: Object.fromEntries(
      Object.entries(response.created ?? {}).map(([key, value]) => [key, value.id]),
    ),
    failures: { ...response.notCreated, ...response.notUpdated, ...response.notDestroyed },
  };
}

/** Calendars and events; each method is one JMAP request. */
export class CalendarApi {
  constructor(
    private readonly client: JmapClient,
    readonly accountId: Id,
  ) {}

  static async open(client: JmapClient): Promise<CalendarApi> {
    return new CalendarApi(client, await client.accountId(CAPABILITIES.calendars));
  }

  async calendars(): Promise<Calendar[]> {
    return (await this.calendarList()).list;
  }

  calendarList(): Promise<GetResponse<Calendar>> {
    return this.client.call<GetResponse<Calendar>>(
      'Calendar/get',
      { accountId: this.accountId, ids: null },
      USING,
    );
  }

  calendarChanges(sinceState: string): Promise<ChangesResponse> {
    return this.client.call('Calendar/changes', { accountId: this.accountId, sinceState }, USING);
  }

  async createCalendar(input: CalendarInput): Promise<Id> {
    const outcome = await this.setCalendars({ create: { calendar: input } });
    firstFailure(outcome.failures['calendar']);
    return outcome.created['calendar'] as Id;
  }

  async updateCalendar(id: Id, patch: Record<string, unknown>): Promise<void> {
    firstFailure((await this.setCalendars({ update: { [id]: patch } })).failures[id]);
  }

  async removeCalendar(id: Id, withEvents = true): Promise<void> {
    const response = await this.client.call<SetResponse<Calendar>>(
      'Calendar/set',
      {
        accountId: this.accountId,
        destroy: [id],
        ...(withEvents ? { onDestroyRemoveEvents: true } : {}),
      },
      USING,
    );
    firstFailure(response.notDestroyed?.[id]);
  }

  async setCalendars(changes: CalendarChangeSet): Promise<SetOutcome> {
    return outcomeOf(
      await this.client.call<SetResponse<Calendar>>(
        'Calendar/set',
        { accountId: this.accountId, ...changes },
        USING,
      ),
    );
  }

  /** Gives a person rights on a calendar, or withdraws them with `null`. */
  async shareCalendar(id: Id, principalId: Id, rights: CalendarRights | null): Promise<void> {
    await this.updateCalendar(id, { [`shareWith/${principalId}`]: rights });
  }

  /**
   * Events overlapping a UTC range, with recurring events expanded by the server into their
   * occurrences in that range, in one request.
   */
  async events(after: string, before: string, calendarId?: Id): Promise<CalendarEvent[]> {
    const batch = this.client.batch();
    const query = batch.call<QueryResponse>(
      'CalendarEvent/query',
      {
        accountId: this.accountId,
        filter: { after, before, ...(calendarId ? { inCalendar: calendarId } : {}) },
        sort: [{ property: 'start', isAscending: true }],
        expandRecurrences: true,
      },
      USING,
    );
    const events = batch.call<GetResponse<CalendarEvent>>(
      'CalendarEvent/get',
      { accountId: this.accountId, '#ids': query.ref('/ids') },
      USING,
    );
    await batch.send();
    return events.result().list;
  }

  /**
   * Every calendar object (events, a recurring series as one object, tasks) with the state that
   * `eventChanges` continues from: the content of the offline copy.
   */
  async allObjects(limit = SCAN_LIMIT): Promise<GetResponse<CalendarEvent>> {
    const batch = this.client.batch();
    const query = batch.call<QueryResponse>(
      'CalendarEvent/query',
      { accountId: this.accountId, filter: null, limit },
      USING,
    );
    const objects = batch.call<GetResponse<CalendarEvent>>(
      'CalendarEvent/get',
      { accountId: this.accountId, '#ids': query.ref('/ids') },
      USING,
    );
    await batch.send();
    return objects.result();
  }

  eventChanges(sinceState: string, maxChanges = 500): Promise<ChangesResponse> {
    return this.client.call(
      'CalendarEvent/changes',
      { accountId: this.accountId, sinceState, maxChanges },
      USING,
    );
  }

  eventsById(ids: readonly Id[]): Promise<GetResponse<CalendarEvent>> {
    return this.client.call('CalendarEvent/get', { accountId: this.accountId, ids }, USING);
  }

  /** The event with this iCalendar UID, or null: how an invitation in a message finds its event. */
  async byUid(uid: string): Promise<CalendarEvent | null> {
    const batch = this.client.batch();
    const query = batch.call<QueryResponse>(
      'CalendarEvent/query',
      { accountId: this.accountId, filter: { uid }, limit: 1 },
      USING,
    );
    const found = batch.call<GetResponse<CalendarEvent>>(
      'CalendarEvent/get',
      { accountId: this.accountId, '#ids': query.ref('/ids') },
      USING,
    );
    await batch.send();
    return found.result().list[0] ?? null;
  }

  /**
   * Tasks of all calendars, open ones first and then by due date. Stalwart keeps them as
   * `@type: Task` calendar objects, so they are selected from the account's calendar objects.
   */
  async tasks(scan = 1000): Promise<CalendarEvent[]> {
    const objects = await this.allObjects(scan);
    const done = (task: CalendarEvent) => (task.progress === 'completed' ? 1 : 0);
    return objects.list
      .filter((object) => object['@type'] === 'Task')
      .sort((a, b) => done(a) - done(b) || (a.due ?? '\uffff').localeCompare(b.due ?? '\uffff'));
  }

  /**
   * Stores an event or task. With `invite`, the server sends the scheduling messages (iMIP
   * invitations or updates) to the participants.
   */
  async save(event: EventInput, id?: Id, invite = false): Promise<Id> {
    const response = await this.client.call<SetResponse<CalendarEvent>>(
      'CalendarEvent/set',
      {
        accountId: this.accountId,
        ...(invite ? { sendSchedulingMessages: true } : {}),
        ...(id ? { update: { [id]: event } } : { create: { event } }),
      },
      USING,
    );
    const failure = id ? response.notUpdated?.[id] : response.notCreated?.['event'];
    if (failure) throw new Error(failure.description ?? failure.type);
    return id ?? (response.created?.['event'] as { id: Id }).id;
  }

  /** Changes only the given properties, leaving server-managed ones (uid, updated…) untouched. */
  async update(id: Id, patch: Record<string, unknown>, invite = false): Promise<void> {
    const response = await this.client.call<SetResponse<CalendarEvent>>(
      'CalendarEvent/set',
      {
        accountId: this.accountId,
        ...(invite ? { sendSchedulingMessages: true } : {}),
        update: { [id]: patch },
      },
      USING,
    );
    firstFailure(response.notUpdated?.[id]);
  }

  async setEvents(changes: EventChangeSet, invite = false): Promise<SetOutcome> {
    return outcomeOf(
      await this.client.call<SetResponse<CalendarEvent>>(
        'CalendarEvent/set',
        { accountId: this.accountId, ...(invite ? { sendSchedulingMessages: true } : {}), ...changes },
        USING,
      ),
    );
  }

  /**
   * Answers an invitation as one participant of the event; the server tells the organizer
   * (iTIP REPLY). The comment travels with the answer.
   */
  async respond(
    id: Id,
    participantId: string,
    status: 'accepted' | 'declined' | 'tentative',
    comment?: string,
  ): Promise<void> {
    const response = await this.client.call<SetResponse<CalendarEvent>>(
      'CalendarEvent/set',
      {
        accountId: this.accountId,
        sendSchedulingMessages: true,
        update: {
          [id]: {
            [`participants/${participantId}/participationStatus`]: status,
            ...(comment ? { [`participants/${participantId}/participationComment`]: comment } : {}),
          },
        },
      },
      USING,
    );
    firstFailure(response.notUpdated?.[id]);
  }

  async remove(id: Id, notify = false): Promise<void> {
    const response = await this.client.call<SetResponse<CalendarEvent>>(
      'CalendarEvent/set',
      { accountId: this.accountId, ...(notify ? { sendSchedulingMessages: true } : {}), destroy: [id] },
      USING,
    );
    firstFailure(response.notDestroyed?.[id]);
  }
}

export type CalendarAccess = 'free-busy' | 'read' | 'write';

/** The rights each level of sharing grants, from least to most. */
export const CALENDAR_ACCESS: Record<CalendarAccess, CalendarRights> = {
  'free-busy': { mayReadFreeBusy: true },
  read: { mayReadFreeBusy: true, mayReadItems: true },
  write: { mayReadFreeBusy: true, mayReadItems: true, mayWriteAll: true, mayWriteOwn: true, mayRSVP: true },
};

/** The level of sharing the given rights amount to. */
export function accessOf(rights: CalendarRights | null | undefined): CalendarAccess {
  if (rights?.mayWriteAll || rights?.mayWriteOwn) return 'write';
  return rights?.mayReadItems ? 'read' : 'free-busy';
}

/** Whether the person may add and change events in the calendar: own calendars carry no rights list. */
export function canWrite(calendar: Pick<Calendar, 'myRights'>): boolean {
  return !calendar.myRights || Boolean(calendar.myRights.mayWriteAll || calendar.myRights.mayWriteOwn);
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
