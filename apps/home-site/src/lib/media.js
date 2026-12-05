// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/home-site/src/lib/media.js
// Responsibility:   Implements media.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
/** Media witryny leżą poza gitem, w katalogu mediów z manifestem sum (apps/home-site/media-manifest.json); strony odwołują się do nich pod /media/. */
export const MEDIA_PREFIX = "/media/";

export const mediaUrl = (path) => `${MEDIA_PREFIX}${path}`;

/** Napisy kampanii leżą w osobnym katalogu, napisy filmów obok pliku wideo. */
function captionBase(base) {
  const slash = base.lastIndexOf("/");
  const folder = slash < 0 ? "" : base.slice(0, slash);
  return folder === "kampania" ? `kampania/napisy/${base.slice(slash + 1)}` : base;
}

/** Funkcja zwraca pliki mediów filmu: wideo w dwóch kontenerach, plakat i napisy w dwóch językach. */
export function filmFiles(medium) {
  const base = medium.file.replace(/\.mp4$/, "");
  const captions = captionBase(base);
  return {
    base,
    sources: [`${base}.webm`, medium.file],
    poster: medium.poster,
    captions: [
      { lang: "pl", label: "Polski", file: `${captions}.pl.vtt` },
      { lang: "en", label: "English", file: `${captions}.en.vtt` },
    ],
  };
}

/** Funkcja zwraca wszystkie pliki mediów użyte przez listę mediów pozycji. */
export function usedMediaFiles(media = []) {
  return media.flatMap((medium) => {
    if (medium.kind !== "film") return [medium.file, ...(medium.poster ? [medium.poster] : [])];
    const film = filmFiles(medium);
    return [...film.sources, film.poster, ...film.captions.map((caption) => caption.file)];
  });
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
