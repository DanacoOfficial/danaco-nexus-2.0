// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-checks/release/serve.mjs
// Responsibility:   Implements serve.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { createReadStream, existsSync, statSync } from "node:fs";
import { createGzip } from "node:zlib";
import { createServer } from "node:http";
import { extname, join, normalize } from "node:path";

const TYPES = { ".html": "text/html; charset=utf-8", ".css": "text/css", ".js": "text/javascript", ".json": "application/json", ".svg": "image/svg+xml", ".png": "image/png", ".woff2": "font/woff2", ".xml": "application/xml", ".txt": "text/plain", ".ico": "image/x-icon", ".webp": "image/webp", ".mp4": "video/mp4", ".webm": "video/webm", ".vtt": "text/vtt" };
const COMPRESSIBLE = new Set([".html", ".css", ".js", ".json", ".svg", ".xml", ".txt", ".vtt"]);

/** Plik odpowiadający adresowi wg reguły podawania witryny: {path}, {path}.html, {path}/index.html. */
function resolveFile(dist, urlPath) {
  const clean = normalize(decodeURIComponent(urlPath)).replace(/^(\.\.[/\\])+/, "").replace(/^\/+/, "");
  return [clean || "index.html", `${clean}.html`, join(clean, "index.html")].map((name) => join(dist, name)).find((file) => existsSync(file) && statSync(file).isFile());
}

/** Prosty serwer statyczny katalogu wariantu (tekst kompresowany gzip jak na hoście produkcyjnym); zwraca { url, close }. Port 0 wybiera wolny port. */
export function serve(dist, port = 0) {
  const server = createServer((request, response) => {
    const file = resolveFile(dist, new URL(request.url, "http://localhost").pathname);
    const notFound = join(dist, "404.html");
    const target = file ?? (existsSync(notFound) ? notFound : null);
    if (!target) return response.writeHead(404).end();
    const headers = { "content-type": TYPES[extname(target)] ?? "application/octet-stream" };
    const gzip = COMPRESSIBLE.has(extname(target)) && /\bgzip\b/.test(request.headers["accept-encoding"] ?? "");
    if (gzip) headers["content-encoding"] = "gzip";
    response.writeHead(file ? 200 : 404, headers);
    if (gzip) createReadStream(target).pipe(createGzip()).pipe(response);
    else createReadStream(target).pipe(response);
  });
  return new Promise((resolve) => server.listen(port, "127.0.0.1", () => resolve({ url: `http://127.0.0.1:${server.address().port}`, close: () => server.close() })));
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
