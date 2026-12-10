// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/cloud-web/src/components/file-dialogs/file-dialogs.tsx
// Responsibility:   Implements file-dialogs.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { Dialog } from "@nexus/design-react";
import type { CloudApi } from "../../api/client.ts";
import type { FileItem } from "../../api/types.ts";
import type { BrowserDialog } from "../file-browser/use-file-browser.ts";
import type { FileActions } from "../file-browser/use-file-actions.ts";
import { NameDialog } from "../name-dialog/name-dialog.tsx";
import { ShareDialog } from "../share-dialog/share-dialog.tsx";

/** Interfejs opisuje właściwości zestawu okien widoku plików. */
export interface FileDialogsProps {
  api: CloudApi;
  dialog: BrowserDialog;
  selected: readonly FileItem[];
  actions: FileActions;
  onClose: () => void;
}

/** Komponent pokazuje okno nowego folderu, zmiany nazwy, usunięcia albo udostępnienia. */
export function FileDialogs({ api, dialog, selected, actions, onClose }: FileDialogsProps) {
  const renamed = dialog.kind === "rename" ? dialog.item : undefined;
  return (
    <>
      <NameDialog
        open={dialog.kind === "create" || renamed !== undefined}
        title={renamed === undefined ? "Nowy folder" : `Zmień nazwę „${renamed.name}”`}
        confirmLabel={renamed === undefined ? "Utwórz" : "Zmień nazwę"}
        initialName={renamed?.name ?? ""}
        onSubmit={(name) => (renamed === undefined ? actions.createFolder(name) : actions.rename(renamed, name))}
        onClose={onClose}
      />
      <Dialog
        open={dialog.kind === "delete"}
        onOpenChange={(open) => {
          if (!open) onClose();
        }}
        variant="destructive"
        title={`Przenieść do kosza: ${selected.length}?`}
        description="Elementy trafią do kosza. Możesz je przywrócić w widoku Kosz."
        confirmLabel="Przenieś do kosza"
        cancelLabel="Anuluj"
        onConfirm={async () => {
          await actions.remove(selected);
          onClose();
        }}
      />
      <ShareDialog api={api} item={dialog.kind === "share" ? dialog.item : undefined} onClose={onClose} />
    </>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
