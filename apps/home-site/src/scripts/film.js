// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/home-site/src/scripts/film.js
// Responsibility:   Implements film.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
/**
 * Plakaty i napisy filmów ładują się dopiero po załadowaniu strony (plakat) albo przy pierwszym odtworzeniu (napisy),
 * żeby nie konkurowały z arkuszami stylów i krojami pisma o pierwsze wyrenderowanie.
 */
function applyPosters() {
  document.querySelectorAll("video[data-poster]").forEach((video) => {
    video.poster = video.dataset.poster;
    video.removeAttribute("data-poster");
  });
}

function readCaptions(video) {
  try { return JSON.parse(video.dataset.captions ?? "[]"); } catch { return []; }
}

function addCaptions(video) {
  readCaptions(video).forEach((caption, index) => {
    const track = document.createElement("track");
    track.kind = "captions";
    track.srclang = caption.lang;
    track.label = caption.label;
    track.src = caption.src;
    video.append(track);
    if (index === 0) track.track.mode = "showing";
  });
}

document.querySelectorAll("video").forEach((video) => video.addEventListener("play", () => addCaptions(video), { once: true }));
if (document.readyState === "complete") applyPosters();
else addEventListener("load", applyPosters, { once: true });

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
