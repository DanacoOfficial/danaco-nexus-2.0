// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/components/address-field/address-field.tsx
// Responsibility:   Implements address-field.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useState } from "react";
import { Button, Tag, TextField } from "@nexus/design-react";
import type { ChatApi } from "../../api/client.ts";
import { ApiError, messageOf } from "../../api/problem.ts";
import type { LookupResult } from "../../api/types.ts";
import "./address-field.css";

/** Interfejs opisuje właściwości pola wyboru osób po dokładnym adresie. */
export interface AddressFieldProps {
  api: ChatApi;
  label: string;
  /** Pole ogranicza wybór do jednej osoby (rozmowa bezpośrednia). */
  single: boolean;
  people: readonly LookupResult[];
  onChange: (people: LookupResult[]) => void;
}

function lookupError(error: unknown): string {
  if (error instanceof ApiError && error.status === 404) return "Nie ma konta Nexus o tym adresie.";
  return messageOf(error);
}

/** Komponent dodaje osoby po dokładnym adresie konta Nexus; adres trafia do `GET /users/lookup`. */
export function AddressField({ api, label, single, people, onChange }: AddressFieldProps) {
  const [address, setAddress] = useState("");
  const [error, setError] = useState<string | undefined>(undefined);
  const [busy, setBusy] = useState(false);
  const add = async () => {
    const value = address.trim();
    if (value === "") return;
    setBusy(true);
    try {
      const found = await api.lookup(value);
      const rest = people.filter((person) => person.sub !== found.sub);
      onChange(single ? [found] : [...rest, found]);
      setAddress("");
      setError(undefined);
    } catch (failure) {
      setError(lookupError(failure));
    } finally {
      setBusy(false);
    }
  };
  return (
    <div className="address-field">
      <div className="address-field-row">
        <TextField
          label={label}
          type="email"
          value={address}
          onChange={setAddress}
          error={error}
          placeholder="adres@danaco-nexus.pl"
          onKeyDown={(event) => {
            if (event.key === "Enter") {
              event.preventDefault();
              void add();
            }
          }}
        />
        <Button variant="secondary" onClick={() => void add()} loading={busy}>
          Dodaj
        </Button>
      </div>
      {people.length > 0 && (
        <ul className="address-field-people" aria-label="Wybrane osoby">
          {people.map((person) => (
            <li key={person.sub}>
              <Tag
                label={person.display_name}
                removeLabel={`Usuń: ${person.display_name}`}
                onRemove={() => onChange(people.filter((item) => item.sub !== person.sub))}
              />
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
