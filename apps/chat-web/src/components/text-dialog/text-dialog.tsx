// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/components/text-dialog/text-dialog.tsx
// Responsibility:   Implements text-dialog.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useEffect, useState } from "react";
import { Dialog, Textarea, TextField } from "@nexus/design-react";
import { messageOf } from "../../api/problem.ts";
import "./text-dialog.css";

/** Interfejs opisuje właściwości okna z jednym polem tekstowym. */
export interface TextDialogProps {
  open: boolean;
  title: string;
  label: string;
  confirmLabel: string;
  initialValue: string;
  maxLength: number;
  multiline?: boolean;
  onSubmit: (value: string) => Promise<void>;
  onClose: () => void;
}

/** Komponent pyta o tekst (nowa treść wiadomości, nazwa grupy) i pokazuje błąd zwrócony przez API. */
export function TextDialog(props: TextDialogProps) {
  const { open, title, label, confirmLabel, initialValue, maxLength, multiline = false, onSubmit, onClose } = props;
  const [value, setValue] = useState(initialValue);
  const [error, setError] = useState<string | undefined>(undefined);
  useEffect(() => {
    if (open) {
      setValue(initialValue);
      setError(undefined);
    }
  }, [open, initialValue]);
  const submit = async () => {
    if (value.trim() === "") {
      setError("Pole nie może być puste.");
      return;
    }
    try {
      await onSubmit(value.trim());
      onClose();
    } catch (failure) {
      setError(messageOf(failure));
    }
  };
  const field = multiline ? (
    <Textarea
      label={label}
      value={value}
      onChange={setValue}
      maxLength={maxLength}
      autoFocus
      {...(error === undefined ? {} : { error })}
    />
  ) : (
    <TextField label={label} value={value} onChange={setValue} maxLength={maxLength} error={error} autoFocus />
  );
  return (
    <Dialog
      open={open}
      onOpenChange={(next) => {
        if (!next) onClose();
      }}
      variant="form"
      title={title}
      confirmLabel={confirmLabel}
      dirty={value !== initialValue}
      onConfirm={submit}
    >
      {field}
    </Dialog>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
