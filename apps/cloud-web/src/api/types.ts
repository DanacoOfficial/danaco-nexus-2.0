// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/cloud-web/src/api/types.ts
// Responsibility:   Implements types.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl

/** Interfejs opisuje plik albo folder dysku (model `FileItem` API). */
export interface FileItem {
  file_id: number;
  path: string;
  name: string;
  type: "file" | "folder";
  mime: string;
  size_bytes: number;
  etag: string;
  modified_at: string;
  favorite: boolean;
}

/** Interfejs opisuje stronę zawartości folderu. */
export interface FilePage {
  items: FileItem[];
  next_cursor: string | null;
}

/** Interfejs opisuje plik po zapisie. */
export interface Written {
  file_id: number;
  path: string;
  etag: string;
  size_bytes: number;
}

/** Interfejs opisuje element kosza. */
export interface TrashEntry {
  item_id: string;
  name: string;
  original_path: string;
  type: string;
  size_bytes: number;
  deleted_at: string;
}

/** Interfejs opisuje stronę kosza. */
export interface TrashPage {
  items: TrashEntry[];
  next_cursor: string | null;
}

/** Interfejs opisuje zajętość miejsca konta (model `Quota` API). */
export interface Quota {
  allowance_bytes: number | null;
  used_bytes: number;
  available_bytes: number | null;
  used_by_source: Record<string, number>;
  measured_at: string;
}

/** Typ wyznacza uprawnienie udostępnienia linkiem. */
export type SharePermission = "read" | "edit";

/** Interfejs opisuje udostępnienie linkiem. */
export interface ShareItem {
  share_id: string;
  type: "link";
  path: string;
  file_id: number;
  permission: SharePermission;
  url: string;
  expires_on: string | null;
  has_password: boolean;
  label: string;
}

/** Interfejs opisuje nowe udostępnienie linkiem. */
export interface ShareDraft {
  path: string;
  permission: SharePermission;
  password?: string;
  expires_on?: string;
  label?: string;
}

/** Interfejs opisuje dane konfiguracji klienta synchronizacji. */
export interface SyncInfo {
  server_url: string;
  webdav_url: string;
  uid: string;
  qr_payload: string;
  apps: Record<string, string>;
}

/** Interfejs opisuje sesję przesyłania kawałkami. */
export interface UploadState {
  upload_id: string;
  path: string;
  size_bytes: number;
  chunk_size: number;
  chunk_count: number;
  received: number[];
  expires_at: string;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
