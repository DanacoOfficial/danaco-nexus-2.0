// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/home-site/tests/media/manifest.test.mjs
// Responsibility:   Implements manifest.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import assert from 'node:assert/strict';
import { mkdtemp, mkdir, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { exceedances, fileKind, collect, verify } from '../../../../tools/home-site-media/manifest.mjs';

test('rodzaj pliku wynika z rozszerzenia i katalogu', () => {
  assert.equal(fileKind('ruch/a.mp4'), 'loop');
  assert.equal(fileKind('film/a.webm'), 'film');
  assert.equal(fileKind('film/okladka.webp'), 'poster');
  assert.equal(fileKind('film/a.vtt'), null);
});

test('przekroczenia wskazuje tylko pliki ponad limit', () => {
  const list = exceedances([
    { path: 'ruch/a.mp4', size: 3 * 1024 * 1024 },
    { path: 'film/a.mp4', size: 3 * 1024 * 1024 },
  ]);
  assert.deepEqual(list.map((p) => p.path), ['ruch/a.mp4']);
});

test('weryfikacja wykrywa zmianę sumy, brak i nadmiar pliku', async () => {
  const root = await mkdtemp(join(tmpdir(), 'media-'));
  await mkdir(join(root, 'film'));
  await writeFile(join(root, 'film/a.vtt'), 'a');
  await writeFile(join(root, 'film/b.vtt'), 'b');
  const manifest = { files: await collect(root) };
  assert.deepEqual(await verify(root, manifest), []);
  await writeFile(join(root, 'film/a.vtt'), 'zmiana');
  await writeFile(join(root, 'film/c.vtt'), 'c');
  manifest.files.push({ path: 'film/d.vtt', size: 1, sha256: 'x' });
  const failures = await verify(root, manifest);
  assert.equal(failures.length, 3);
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
