// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/src/components/report-dialog/report-dialog.tsx
// Responsibility:   Implements report-dialog.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useEffect, useState } from "react";
import { Dialog, Select, Textarea } from "@nexus/design-react";
import { messageOf } from "../../api/problem.ts";
import type { ReportReason } from "../../api/types.ts";
import "./report-dialog.css";

/** Interfejs opisuje właściwości okna zgłoszenia nadużycia. */
export interface ReportDialogProps {
  open: boolean;
  subject: string;
  onSubmit: (reason: ReportReason, comment: string) => Promise<void>;
  onClose: () => void;
}

const REASONS = [
  { value: "spam", label: "Spam lub reklama" },
  { value: "harassment", label: "Nękanie lub obraźliwe treści" },
  { value: "illegal", label: "Treści niezgodne z prawem" },
  { value: "other", label: "Inny powód" },
] as const;

/** Komponent zbiera powód i opis zgłoszenia; zgłoszenie trafia do moderacji z kopią wskazanych wiadomości. */
export function ReportDialog({ open, subject, onSubmit, onClose }: ReportDialogProps) {
  const [reason, setReason] = useState<ReportReason | null>(null);
  const [comment, setComment] = useState("");
  const [error, setError] = useState<string | undefined>(undefined);
  useEffect(() => {
    if (open) {
      setReason(null);
      setComment("");
      setError(undefined);
    }
  }, [open]);
  const submit = async () => {
    if (reason === null) {
      setError("Wybierz powód zgłoszenia.");
      return;
    }
    try {
      await onSubmit(reason, comment.trim());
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
      title="Zgłoś nadużycie"
      description={`Zgłoszenie dotyczy: ${subject}. Moderacja Nexus otrzyma kopię wskazanych wiadomości.`}
      confirmLabel="Wyślij zgłoszenie"
      dirty={reason !== null || comment !== ""}
      onConfirm={submit}
    >
      <div className="report-dialog-fields">
        <Select
                  label="Powód"
                  value={reason}
                  onChange={setReason}
                  options={REASONS}
                  placeholder="Wybierz powód"
                  {...(error === undefined ? {} : { error })}
                />
        <Textarea label="Opis" optional value={comment} onChange={setComment} maxLength={1000} minRows={3} />
      </div>
    </Dialog>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
