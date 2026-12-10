// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/src/push.ts
// Responsibility:   Implements push.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { JmapClient } from './client.ts';
import { expandTemplate } from './client.ts';
import type { StateChange } from './types.ts';

export interface ServerSentEvent {
  event: string;
  data: string;
  id: string | null;
}

/**
 * Incremental parser of the `text/event-stream` format (HTML Living Standard §9.2). Feeding chunks
 * split at arbitrary positions yields the same events as feeding the whole stream at once.
 */
export class EventStreamParser {
  private buffer = '';
  private event = '';
  private data: string[] = [];
  private id: string | null = null;

  feed(chunk: string): ServerSentEvent[] {
    this.buffer += chunk;
    const events: ServerSentEvent[] = [];
    let newline = /\r\n|\r|\n/.exec(this.buffer);
    // A lone trailing CR may be the first half of CRLF; it is kept until the next chunk decides.
    while (newline && !(newline[0] === '\r' && newline.index === this.buffer.length - 1)) {
      const line = this.buffer.slice(0, newline.index);
      this.buffer = this.buffer.slice(newline.index + newline[0].length);
      const dispatched = this.line(line);
      if (dispatched) events.push(dispatched);
      newline = /\r\n|\r|\n/.exec(this.buffer);
    }
    return events;
  }

  private line(line: string): ServerSentEvent | null {
    if (line === '') {
      if (this.data.length === 0) {
        this.event = '';
        return null;
      }
      const event = { event: this.event || 'message', data: this.data.join('\n'), id: this.id };
      this.event = '';
      this.data = [];
      return event;
    }
    if (line.startsWith(':')) return null;
    const colon = line.indexOf(':');
    const field = colon < 0 ? line : line.slice(0, colon);
    let value = colon < 0 ? '' : line.slice(colon + 1);
    if (value.startsWith(' ')) value = value.slice(1);
    if (field === 'event') this.event = value;
    else if (field === 'data') this.data.push(value);
    else if (field === 'id' && !value.includes('\0')) this.id = value;
    return null;
  }
}

export interface PushOptions {
  /** Data types to watch, for example `['Email', 'Mailbox']`; `*` watches everything. */
  types: readonly string[] | '*';
  /** Seconds between keep-alive pings requested from the server. */
  pingSeconds?: number;
  onStateChange: (change: StateChange) => void;
  /** Called when the stream ends or fails; the caller decides about reconnecting (see `reconnectDelay`). */
  onClose?: (error: unknown) => void;
}

/** Exponential back-off with full jitter, capped at five minutes. */
export function reconnectDelay(attempt: number, random: () => number = Math.random): number {
  const ceiling = Math.min(300_000, 1000 * 2 ** Math.min(attempt, 12));
  return Math.floor(random() * ceiling);
}

/**
 * Subscribes to JMAP push over the session's event source (RFC 8620 §7.3). It streams through
 * `fetch`, not `EventSource`, because the access token travels in the Authorization header, which
 * browsers' EventSource cannot send. Returns a function that ends the subscription.
 */
export async function subscribe(client: JmapClient, options: PushOptions): Promise<() => void> {
  const session = await client.connect();
  const controller = new AbortController();
  const url = expandTemplate(session.eventSourceUrl, {
    types: options.types === '*' ? '*' : options.types.join(','),
    closeafter: 'no',
    ping: String(options.pingSeconds ?? 60),
  });
  const response = await client.authorizedFetch(url, {
    headers: { accept: 'text/event-stream' },
    signal: controller.signal,
  });
  if (!response.ok || !response.body) {
    throw new Error(`Event source refused: HTTP ${response.status}`);
  }
  // `TextDecoder` with `stream` instead of `TextDecoderStream`: the phone's JavaScript engine has no stream decoder.
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  const parser = new EventStreamParser();
  void (async () => {
    let failure: unknown = null;
    try {
      for (;;) {
        const { done, value } = await reader.read();
        if (done) break;
        for (const event of parser.feed(decoder.decode(value, { stream: true }))) {
          if (event.event !== 'state') continue;
          // Anything else on the state channel (future object types) is ignored, not trusted.
          const change = JSON.parse(event.data) as { '@type'?: unknown };
          if (change['@type'] === 'StateChange') options.onStateChange(change as StateChange);
        }
      }
    } catch (error) {
      failure = controller.signal.aborted ? null : error;
    }
    options.onClose?.(failure);
  })();
  return () => {
    controller.abort();
  };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
