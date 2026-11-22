// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
/** Czy plik wygląda na wideo (po typie MIME lub rozszerzeniu). */
export function isVideo(mime: string, name: string): boolean {
  return mime.startsWith("video/") || /\.(mp4|mov|mkv|webm|avi)$/i.test(name);
}
