import assert from 'node:assert/strict';
import { mkdtemp, mkdir, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { przekroczenia, rodzajPliku, zbierz, zweryfikuj } from '../../tools/media/manifest.mjs';

test('rodzaj pliku wynika z rozszerzenia i katalogu', () => {
  assert.equal(rodzajPliku('ruch/a.mp4'), 'petla');
  assert.equal(rodzajPliku('film/a.webm'), 'film');
  assert.equal(rodzajPliku('film/okladka.webp'), 'plakat');
  assert.equal(rodzajPliku('film/a.vtt'), null);
});

test('przekroczenia wskazuje tylko pliki ponad limit', () => {
  const lista = przekroczenia([
    { sciezka: 'ruch/a.mp4', rozmiar: 3 * 1024 * 1024 },
    { sciezka: 'film/a.mp4', rozmiar: 3 * 1024 * 1024 },
  ]);
  assert.deepEqual(lista.map((p) => p.sciezka), ['ruch/a.mp4']);
});

test('weryfikacja wykrywa zmianę sumy, brak i nadmiar pliku', async () => {
  const korzen = await mkdtemp(join(tmpdir(), 'media-'));
  await mkdir(join(korzen, 'film'));
  await writeFile(join(korzen, 'film/a.vtt'), 'a');
  await writeFile(join(korzen, 'film/b.vtt'), 'b');
  const manifest = { pliki: await zbierz(korzen) };
  assert.deepEqual(await zweryfikuj(korzen, manifest), []);
  await writeFile(join(korzen, 'film/a.vtt'), 'zmiana');
  await writeFile(join(korzen, 'film/c.vtt'), 'c');
  manifest.pliki.push({ sciezka: 'film/d.vtt', rozmiar: 1, sha256: 'x' });
  const bledy = await zweryfikuj(korzen, manifest);
  assert.equal(bledy.length, 3);
});
