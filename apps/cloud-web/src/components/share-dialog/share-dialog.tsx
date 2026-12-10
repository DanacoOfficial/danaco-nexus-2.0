// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/cloud-web/src/components/share-dialog/share-dialog.tsx
// Responsibility:   Implements share-dialog.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useState } from "react";
import { Dialog, PasswordField, Select, TextField } from "@nexus/design-react";
import type { CloudApi } from "../../api/client.ts";
import type { FileItem, ShareDraft, SharePermission } from "../../api/types.ts";
import { ShareLink } from "../share-link/share-link.tsx";
import { useShares } from "./use-shares.ts";
import "./share-dialog.css";

/** Interfejs opisuje właściwości okna udostępniania. */
export interface ShareDialogProps {
  api: CloudApi;
  item: FileItem | undefined;
  onClose: () => void;
}

const PERMISSIONS = [
  { value: "read", label: "Tylko odczyt" },
  { value: "edit", label: "Odczyt i zmiany" },
] as const;

/** Najkrótsze hasło linku przyjmowane przez API ma tyle znaków. */
export const MIN_SHARE_PASSWORD = 8;

const DATE_PATTERN = /^\d{4}-\d{2}-\d{2}$/;

/** Funkcja sprawdza hasło i datę ważności linku i zwraca opis błędu albo `undefined`. */
export function draftError(password: string, expires: string, today: string): string | undefined {
  if (password !== "" && password.length < MIN_SHARE_PASSWORD) {
    return `Hasło linku musi mieć co najmniej ${MIN_SHARE_PASSWORD} znaków.`;
  }
  if (expires === "") return undefined;
  if (!DATE_PATTERN.test(expires) || Number.isNaN(Date.parse(expires))) return "Podaj datę w formacie RRRR-MM-DD.";
  if (expires <= today) return "Data ważności musi być późniejsza niż dzisiaj.";
  return undefined;
}

function draftOf(path: string, permission: SharePermission, password: string, expires: string): ShareDraft {
  const draft: ShareDraft = { path, permission };
  if (password !== "") draft.password = password;
  if (expires !== "") draft.expires_on = expires;
  return draft;
}

/** Komponent pokazuje linki udostępnienia elementu i pozwala utworzyć albo usunąć link. */
export function ShareDialog({ api, item, onClose }: ShareDialogProps) {
  const { shares, error, setError, create, remove } = useShares(api, item?.path);
  const [permission, setPermission] = useState<SharePermission>("read");
  const [password, setPassword] = useState("");
  const [expires, setExpires] = useState("");

  const submit = async () => {
    if (item === undefined) return;
    const invalid = draftError(password, expires, new Date().toISOString().slice(0, 10));
    if (invalid !== undefined) {
      setError(invalid);
      return;
    }
    if (await create(draftOf(item.path, permission, password, expires))) setPassword("");
  };

  return (
    <Dialog
      open={item !== undefined}
      onOpenChange={(open) => {
        if (!open) onClose();
      }}
      variant="form"
      title={item === undefined ? "Udostępnij" : `Udostępnij „${item.name}”`}
      confirmLabel="Utwórz link"
      cancelLabel="Zamknij"
      onConfirm={submit}
    >
      <div className="share-dialog">
        {shares.length > 0 ? (
          <ul className="share-dialog-list" aria-label="Aktywne linki">
            {shares.map((share) => (
              <ShareLink key={share.share_id} share={share} onDelete={remove} />
            ))}
          </ul>
        ) : (
          <p className="share-dialog-empty">Ten element nie ma jeszcze linku udostępnienia.</p>
        )}
        <Select label="Uprawnienie" value={permission} options={PERMISSIONS} onChange={setPermission} />
        <PasswordField label="Hasło linku (opcjonalne)" value={password} onChange={setPassword} autoComplete="new-password" />
        <TextField
          label="Ważny do (opcjonalne)"
          description="Data w formacie RRRR-MM-DD, na przykład 2027-01-31."
          inputMode="numeric"
          value={expires}
          onChange={setExpires}
        />
        {error !== undefined && (
          <p className="share-dialog-error" role="alert">
            {error}
          </p>
        )}
      </div>
    </Dialog>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
