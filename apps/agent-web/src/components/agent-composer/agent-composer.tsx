// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/agent-web/src/components/agent-composer/agent-composer.tsx
// Responsibility:   Implements agent-composer.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl

import { useState } from "react";
import { IconButton, Textarea } from "@nexus/design-react";
import { IconSend, IconStop } from "@nexus/design-icons/react";
import "./agent-composer.css";

/** Stała podaje największą długość polecenia (limit `input.text` w `POST /runs`). */
export const MAX_PROMPT_LENGTH = 100_000;

/** Interfejs opisuje właściwości pola polecenia dla agenta. */
export interface AgentComposerProps {
  /** Pole mówi, czy w rozmowie trwa przebieg; wtedy obok pola jest przycisk zatrzymania. */
  busy: boolean;
  disabledReason: string | undefined;
  onSend: (text: string) => void;
  onStop: () => void;
}

/** Komponent zbiera polecenie; Enter wysyła, Shift+Enter dodaje wiersz, a w czasie pracy wysłanie dopisuje. */
export function AgentComposer({ busy, disabledReason, onSend, onStop }: AgentComposerProps) {
  const [text, setText] = useState("");
  const submit = () => {
    const trimmed = text.trim();
    if (trimmed === "" || disabledReason !== undefined) return;
    onSend(trimmed);
    setText("");
  };
  return (
    <form
      className="agent-composer"
      onSubmit={(event) => {
        event.preventDefault();
        submit();
      }}
    >
      {disabledReason !== undefined && <p className="agent-composer-note">{disabledReason}</p>}
      <div className="agent-composer-field">
        <Textarea
          label="Polecenie dla agenta"
          hideLabel
          value={text}
          onChange={setText}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
              event.preventDefault();
              submit();
            }
          }}
          minRows={1}
          maxRows={8}
          maxLength={MAX_PROMPT_LENGTH}
          placeholder={busy ? "Dopisz uwagę do trwającej pracy" : "Napisz, co agent ma zrobić"}
          disabled={disabledReason !== undefined}
        />
      </div>
      <div className="agent-composer-actions">
        {busy && <IconButton icon={<IconStop size={20} />} label="Zatrzymaj" onClick={onStop} />}
        <IconButton
          type="submit"
          icon={<IconSend size={20} />}
          label={busy ? "Dopisz" : "Wyślij"}
          variant="primary"
          disabled={disabledReason !== undefined || text.trim() === ""}
        />
      </div>
    </form>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
