// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/cloud-web/src/components/file-toolbar/file-toolbar.tsx
// Responsibility:   Implements file-toolbar.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useRef } from "react";
import { Button } from "@nexus/design-react";
import "./file-toolbar.css";

/** Interfejs opisuje właściwości paska narzędzi folderu. */
export interface FileToolbarProps {
  selectedCount: number;
  onUpload: (files: File[]) => void;
  onCreateFolder: () => void;
  onDownload: () => void;
  onDelete: () => void;
}

/** Komponent pokazuje działania na bieżącym folderze i na zaznaczonych elementach. */
export function FileToolbar({ selectedCount, onUpload, onCreateFolder, onDownload, onDelete }: FileToolbarProps) {
  const input = useRef<HTMLInputElement>(null);
  const none = selectedCount === 0;
  return (
    <div className="file-toolbar" role="toolbar" aria-label="Działania na plikach">
      <input
        ref={input}
        className="file-toolbar-input"
        type="file"
        multiple
        aria-label="Wybierz pliki do przesłania"
        tabIndex={-1}
        onChange={(event) => {
          const files = Array.from(event.currentTarget.files ?? []);
          event.currentTarget.value = "";
          if (files.length > 0) onUpload(files);
        }}
      />
      <Button onClick={() => input.current?.click()}>Prześlij pliki</Button>
      <Button variant="secondary" onClick={onCreateFolder}>
        Nowy folder
      </Button>
      <span className="file-toolbar-selection" aria-live="polite">
        {none ? "" : `Zaznaczono: ${selectedCount}`}
      </span>
      <Button variant="secondary" disabled={none} onClick={onDownload}>
        Pobierz
      </Button>
      <Button variant="danger" disabled={none} onClick={onDelete}>
        Usuń
      </Button>
    </div>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
