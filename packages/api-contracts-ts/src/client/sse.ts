// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/api-contracts-ts/src/client/sse.ts
// Responsibility:   Implements sse.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { StreamEvent } from "./transport.js";

const LINE_BREAK = /\r\n|\n|\r/;

/** Przyrostowy parser `text/event-stream` (WHATWG HTML, rozdz. 9.2). */
export class SseParser {
  private buffer = "";
  private event = "";
  private data: string[] = [];
  private id: string | undefined;

  push(chunk: string): StreamEvent[] {
    this.buffer += chunk;
    const lines = this.buffer.split(LINE_BREAK);
    this.buffer = lines.pop() ?? "";
    return lines.flatMap((line) => this.consume(line));
  }

  private consume(line: string): StreamEvent[] {
    if (line === "") return this.dispatch();
    if (line.startsWith(":")) return [];
    const separator = line.indexOf(":");
    const field = separator === -1 ? line : line.slice(0, separator);
    const raw = separator === -1 ? "" : line.slice(separator + 1);
    const value = raw.startsWith(" ") ? raw.slice(1) : raw;
    if (field === "event") this.event = value;
    else if (field === "data") this.data.push(value);
    else if (field === "id") this.id = value;
    return [];
  }

  private dispatch(): StreamEvent[] {
    if (this.data.length === 0) {
      this.event = "";
      return [];
    }
    const message: StreamEvent = { event: this.event || "message", data: this.data.join("\n") };
    if (this.id !== undefined) message.id = this.id;
    this.event = "";
    this.data = [];
    return [message];
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
