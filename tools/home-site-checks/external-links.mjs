// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-checks/external-links.mjs
// Responsibility:   Implements external-links.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { distDirectory, finish, readJson } from "./shared.mjs";
import { loadPages } from "./html.mjs";

const TIMEOUT_MS = 15000;
const OWN_HOSTS = /(^|\.)danaco-nexus\.pl$/;
const exceptions = readJson(join(dirname(fileURLToPath(import.meta.url)), "external-links-exceptions.json")).exceptions;

async function status(url) {
  for (const method of ["HEAD", "GET"]) {
    try {
      const response = await fetch(url, { method, redirect: "follow", signal: AbortSignal.timeout(TIMEOUT_MS) });
      if (response.status < 400) return response.status;
      if (method === "GET") return response.status;
    } catch (error) {
      if (method === "GET") return error.name;
    }
  }
  return "brak odpowiedzi";
}

const links = new Map();
for (const page of loadPages(distDirectory())) {
  for (const anchor of page.root.querySelectorAll("a[href^='https://'], a[href^='http://']")) {
    const url = new URL(anchor.getAttribute("href"));
    if (OWN_HOSTS.test(url.hostname) || exceptions.some((item) => item.host === url.hostname)) continue;
    links.set(url.href.split("#")[0], page.path);
  }
}
const errors = [];
for (const [url, page] of links) {
  const result = await status(url);
  if (typeof result !== "number" || result >= 400) errors.push(`${page}: ${url} (${result})`);
}
finish("external-links", errors, `${links.size} odnośników zewnętrznych odpowiada`);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
