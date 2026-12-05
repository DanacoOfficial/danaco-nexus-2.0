// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-media/manifest.mjs
// Responsibility:   Implements manifest.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { createHash } from 'node:crypto';
import { createReadStream } from 'node:fs';
import { readdir, readFile, stat, writeFile } from 'node:fs/promises';
import { join, relative, sep } from 'node:path';

export const BUDGETS = {
  loop: { limit: 2 * 1024 * 1024, description: 'pętla (ruch/**) do 2 MB' },
  film: { limit: 15 * 1024 * 1024, description: 'film po kliknięciu do 15 MB' },
  poster: { limit: 150 * 1024, description: 'plakat do 150 kB' },
};

const VIDEO = new Set(['.mp4', '.webm']);
const IMAGES = new Set(['.png', '.webp']);

export function fileKind(path) {
  const dot = path.lastIndexOf('.');
  const extension = dot < 0 ? '' : path.slice(dot).toLowerCase();
  if (VIDEO.has(extension)) return path.startsWith('ruch/') ? 'loop' : 'film';
  if (IMAGES.has(extension)) return 'poster';
  return null;
}

export function exceedances(files) {
  const result = [];
  for (const file of files) {
    const kind = fileKind(file.path);
    if (kind && file.size > BUDGETS[kind].limit) {
      result.push({ path: file.path, kind, size: file.size, limit: BUDGETS[kind].limit });
    }
  }
  return result;
}

async function allFiles(directory) {
  const result = [];
  for (const wpis of await readdir(directory, { withFileTypes: true })) {
    const path = join(directory, wpis.name);
    if (wpis.isDirectory()) result.push(...(await allFiles(path)));
    else if (wpis.isFile()) result.push(path);
  }
  return result;
}

export function sum(path) {
  return new Promise((resolve, reject) => {
    const shortcut = createHash('sha256');
    createReadStream(path)
      .on('data', (porcja) => shortcut.update(porcja))
      .on('error', reject)
      .on('end', () => resolve(shortcut.digest('hex')));
  });
}

export async function collect(root) {
  const files = [];
  for (const path of await allFiles(root)) {
    const relativePath = relative(root, path).split(sep).join('/');
    files.push({ path: relativePath, size: (await stat(path)).size, sha256: await sum(path) });
  }
  return files.sort((a, b) => a.path.localeCompare(b.path));
}

export async function verify(root, manifest) {
  const failures = [];
  const expected = new Set(manifest.files.map((p) => p.path));
  for (const file of manifest.files) {
    try {
      const sha = await sum(join(root, file.path));
      if (sha !== file.sha256) failures.push(`inna suma: ${file.path}`);
    } catch {
      failures.push(`brak pliku: ${file.path}`);
    }
  }
  for (const file of await collect(root)) {
    if (!expected.has(file.path)) failures.push(`plik spoza manifestu: ${file.path}`);
  }
  return failures;
}

async function main() {
  const [command, root, manifestFile] = process.argv.slice(2);
  if (!['buduj', 'check', 'budzety'].includes(command) || !root || !manifestFile) {
    console.error('użycie: manifest.mjs buduj|sprawdz|budzety <katalog mediów> <plik manifestu>');
    process.exit(2);
  }
  if (command === 'buduj') {
    const files = await collect(root);
    await writeFile(manifestFile, `${JSON.stringify({ algorithm: 'sha256', files }, null, 1)}\n`);
    console.log(`zapisano ${files.length} plików`);
    return;
  }
  const manifest = JSON.parse(await readFile(manifestFile, 'utf8'));
  if (command === 'check') {
    const failures = await verify(root, manifest);
    failures.forEach((failure) => console.error(failure));
    console.log(failures.length === 0 ? `zgodne sumy: ${manifest.files.length}` : `błędy: ${failures.length}`);
    process.exit(failures.length === 0 ? 0 : 1);
  }
  const list = exceedances(manifest.files);
  list.forEach((p) => console.error(`${p.kind} ${p.path}: ${p.size} B > ${p.limit} B`));
  console.log(list.length === 0 ? 'limity rozmiaru mediów spełnione' : `przekroczenia limitów rozmiaru mediów: ${list.length}`);
  process.exit(list.length === 0 ? 0 : 1);
}

if (import.meta.url === `file://${process.argv[1]}`) await main();

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
