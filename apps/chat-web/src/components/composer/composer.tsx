// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/components/composer/composer.tsx
// Responsibility:   Implements composer.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useState } from "react";
import { IconButton, Textarea } from "@nexus/design-react";
import { IconSend } from "@nexus/design-icons/react";
import "./composer.css";

/** Wiadomość ma najwyżej tyle znaków (limit API). */
export const MAX_MESSAGE_LENGTH = 4000;

/** Interfejs opisuje właściwości pola nowej wiadomości. */
export interface ComposerProps {
  disabledReason: string | undefined;
  onSend: (text: string) => void;
  onTyping: (active: boolean) => void;
}

/** Komponent zbiera treść wiadomości; Enter wysyła, Shift+Enter dodaje nowy wiersz. */
export function Composer({ disabledReason, onSend, onTyping }: ComposerProps) {
  const [text, setText] = useState("");
  const submit = () => {
    const trimmed = text.trim();
    if (trimmed === "" || disabledReason !== undefined) return;
    onSend(trimmed);
    onTyping(false);
    setText("");
  };
  const change = (value: string) => {
    setText(value);
    onTyping(value.trim() !== "");
  };
  return (
    <form
      className="composer"
      onSubmit={(event) => {
        event.preventDefault();
        submit();
      }}
    >
      {disabledReason !== undefined && <p className="composer-note">{disabledReason}</p>}
      <div className="composer-field">
        <Textarea
          label="Wiadomość"
          hideLabel
          value={text}
          onChange={change}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
              event.preventDefault();
              submit();
            }
          }}
          minRows={1}
          maxRows={6}
          maxLength={MAX_MESSAGE_LENGTH}
          placeholder="Napisz wiadomość"
          disabled={disabledReason !== undefined}
        />
      </div>
      <IconButton
        type="submit"
        icon={<IconSend size={20} />}
        label="Wyślij"
        variant="primary"
        disabled={disabledReason !== undefined || text.trim() === ""}
      />
    </form>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
