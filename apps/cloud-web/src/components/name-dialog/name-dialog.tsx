// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/cloud-web/src/components/name-dialog/name-dialog.tsx
// Responsibility:   Implements name-dialog.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useEffect, useState } from "react";
import { Dialog, TextField } from "@nexus/design-react";
import { messageOf } from "../../api/problem.ts";
import { nameError } from "../../format.ts";

/** Interfejs opisuje właściwości okna nazwy elementu. */
export interface NameDialogProps {
  open: boolean;
  title: string;
  confirmLabel: string;
  initialName: string;
  onSubmit: (name: string) => Promise<void>;
  onClose: () => void;
}

/** Komponent pyta o nazwę nowego folderu albo nową nazwę elementu i sprawdza ją przed wysłaniem. */
export function NameDialog({ open, title, confirmLabel, initialName, onSubmit, onClose }: NameDialogProps) {
  const [name, setName] = useState(initialName);
  const [error, setError] = useState<string | undefined>(undefined);

  useEffect(() => {
    if (open) {
      setName(initialName);
      setError(undefined);
    }
  }, [open, initialName]);

  const submit = async () => {
    const invalid = nameError(name);
    if (invalid !== undefined) {
      setError(invalid);
      return;
    }
    try {
      await onSubmit(name.trim());
      onClose();
    } catch (failure) {
      setError(messageOf(failure));
    }
  };

  return (
    <Dialog
      open={open}
      onOpenChange={(next) => {
        if (!next) onClose();
      }}
      variant="form"
      title={title}
      confirmLabel={confirmLabel}
      cancelLabel="Anuluj"
      dirty={name !== initialName}
      onConfirm={submit}
    >
      <TextField label="Nazwa" value={name} onChange={setName} error={error} autoFocus />
    </Dialog>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
