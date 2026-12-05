// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-downloads/downloads.mjs
// Responsibility:   Implements downloads.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { validate } from "../home-site-schema/schema.mjs";

const schemaPath = fileURLToPath(new URL("../../contracts/schemas/home-site/downloads.schema.json", import.meta.url));

export async function loadSchema() {
  return JSON.parse(await readFile(schemaPath, "utf8"));
}

export async function validateDownloads(entries) {
  const errors = validate(await loadSchema(), entries);
  const seenKeys = new Set();
  entries.forEach?.((entry, i) => {
    const key = `${entry.app}/${entry.platform}/${entry.format}/${entry.version}`;
    if (seenKeys.has(key)) errors.push(`$[${i}]: duplikat pozycji ${key}`);
    seenKeys.add(key);
  });
  return errors;
}

export async function loadManifest(source) {
  if (/^https:\/\//.test(source)) {
    const response = await fetch(source, { headers: { accept: "application/json" } });
    if (!response.ok) throw new Error(`manifest pobierania: HTTP ${response.status}`);
    return response.json();
  }
  return JSON.parse(await readFile(source, "utf8"));
}

const timeoutMs = 15000;

async function status(url) {
  const send = (method) => fetch(url, { method, redirect: "follow", signal: AbortSignal.timeout(timeoutMs) });
  let response = await send("HEAD");
  if (response.status === 405 || response.status === 501) response = await send("GET");
  await response.body?.cancel();
  return response.status;
}

export async function checkUrls(urls, exceptions = []) {
  const errors = [];
  for (const url of urls) {
    if (exceptions.includes(url)) continue;
    try {
      const code = await status(url);
      if (code !== 200) errors.push(`${url}: HTTP ${code}`);
    } catch (error) {
      errors.push(`${url}: ${error.message}`);
    }
  }
  return errors;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
