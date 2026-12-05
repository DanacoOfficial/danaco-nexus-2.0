// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/src/registry.ts
// Responsibility:   Implements registry.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { loadJson } from "@nexus/api-contracts";

const REGISTRY_FILE = "events/registry.json";

/** Błąd oznacza publikację albo odczyt sprzeczne z rejestrem typów. */
export class RegistryViolationError extends Error {}

export interface EventType {
  readonly name: string;
  readonly owner: string;
  readonly sources: readonly string[];
  readonly dataVersion: number;
  readonly objectIdRequired: boolean;
  readonly consumers: readonly string[];
  readonly status: string;
}

interface RegistryDocument {
  groups: Record<string, string>;
  types: {
    type: string;
    owner: string;
    source: string[];
    data_version: number;
    object_id_required: boolean;
    consumers: string[];
    status: string;
  }[];
}

/** Rejestr typów zdarzeń (`contracts/events/registry.json`): kto publikuje i kto czyta. */
export class EventRegistry {
  readonly groups: ReadonlyMap<string, string>;
  readonly types: ReadonlyMap<string, EventType>;

  constructor(document: RegistryDocument) {
    this.groups = new Map(Object.entries(document.groups));
    this.types = new Map(
      document.types.map((entry) => [
        entry.type,
        {
          name: entry.type,
          owner: entry.owner,
          sources: entry.source,
          dataVersion: entry.data_version,
          objectIdRequired: entry.object_id_required,
          consumers: entry.consumers,
          status: entry.status,
        },
      ]),
    );
  }

  eventType(name: string): EventType {
    const entry = this.types.get(name);
    if (entry === undefined) throw new RegistryViolationError(`typ spoza rejestru: ${name}`);
    return entry;
  }

  checkPublication(name: string, source: string): EventType {
    const entry = this.eventType(name);
    if (!entry.sources.includes(source)) {
      throw new RegistryViolationError(
        `źródło ${source} niedozwolone dla ${name}; dozwolone: ${entry.sources.join(", ")}`,
      );
    }
    return entry;
  }

  groupOwner(group: string): string {
    const owner = this.groups.get(group);
    if (owner === undefined) throw new RegistryViolationError(`grupa spoza rejestru: ${group}`);
    return owner;
  }

  /** Właściciele strumieni, z których grupa czyta typy ze swoją pozycją na liście konsumentów. */
  streamsOfGroup(group: string): string[] {
    this.groupOwner(group);
    const owners = [...this.types.values()].filter((t) => t.consumers.includes(group)).map((t) => t.owner);
    return [...new Set(owners)].sort();
  }

  groupsOfComponent(componentId: string): string[] {
    return [...this.groups].filter(([, owner]) => owner === componentId).map(([group]) => group).sort();
  }
}

let defaultRegistryInstance: EventRegistry | undefined;

export function defaultRegistry(): EventRegistry {
  defaultRegistryInstance ??= new EventRegistry(loadJson<RegistryDocument>(REGISTRY_FILE));
  return defaultRegistryInstance;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
