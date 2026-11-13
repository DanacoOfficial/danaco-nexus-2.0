import { createHash } from 'node:crypto';
import { createReadStream } from 'node:fs';
import { readdir, readFile, stat, writeFile } from 'node:fs/promises';
import { join, relative, sep } from 'node:path';

export const BUDZETY = {
  petla: { limit: 2 * 1024 * 1024, opis: 'pętla (ruch/**) do 2 MB' },
  film: { limit: 15 * 1024 * 1024, opis: 'film po kliknięciu do 15 MB' },
  plakat: { limit: 150 * 1024, opis: 'plakat do 150 kB' },
};

const WIDEO = new Set(['.mp4', '.webm']);
const OBRAZY = new Set(['.png', '.webp']);

export function rodzajPliku(sciezka) {
  const kropka = sciezka.lastIndexOf('.');
  const rozszerzenie = kropka < 0 ? '' : sciezka.slice(kropka).toLowerCase();
  if (WIDEO.has(rozszerzenie)) return sciezka.startsWith('ruch/') ? 'petla' : 'film';
  if (OBRAZY.has(rozszerzenie)) return 'plakat';
  return null;
}

export function przekroczenia(pliki) {
  const wynik = [];
  for (const plik of pliki) {
    const rodzaj = rodzajPliku(plik.sciezka);
    if (rodzaj && plik.rozmiar > BUDZETY[rodzaj].limit) {
      wynik.push({ sciezka: plik.sciezka, rodzaj, rozmiar: plik.rozmiar, limit: BUDZETY[rodzaj].limit });
    }
  }
  return wynik;
}

async function wszystkiePliki(katalog) {
  const wynik = [];
  for (const wpis of await readdir(katalog, { withFileTypes: true })) {
    const sciezka = join(katalog, wpis.name);
    if (wpis.isDirectory()) wynik.push(...(await wszystkiePliki(sciezka)));
    else if (wpis.isFile()) wynik.push(sciezka);
  }
  return wynik;
}

export function suma(sciezka) {
  return new Promise((resolve, reject) => {
    const skrot = createHash('sha256');
    createReadStream(sciezka)
      .on('data', (porcja) => skrot.update(porcja))
      .on('error', reject)
      .on('end', () => resolve(skrot.digest('hex')));
  });
}

export async function zbierz(korzen) {
  const pliki = [];
  for (const sciezka of await wszystkiePliki(korzen)) {
    const wzgledna = relative(korzen, sciezka).split(sep).join('/');
    pliki.push({ sciezka: wzgledna, rozmiar: (await stat(sciezka)).size, sha256: await suma(sciezka) });
  }
  return pliki.sort((a, b) => a.sciezka.localeCompare(b.sciezka));
}

export async function zweryfikuj(korzen, manifest) {
  const bledy = [];
  const oczekiwane = new Set(manifest.pliki.map((p) => p.sciezka));
  for (const plik of manifest.pliki) {
    try {
      const sha = await suma(join(korzen, plik.sciezka));
      if (sha !== plik.sha256) bledy.push(`inna suma: ${plik.sciezka}`);
    } catch {
      bledy.push(`brak pliku: ${plik.sciezka}`);
    }
  }
  for (const plik of await zbierz(korzen)) {
    if (!oczekiwane.has(plik.sciezka)) bledy.push(`plik spoza manifestu: ${plik.sciezka}`);
  }
  return bledy;
}

async function main() {
  const [polecenie, korzen, plikManifestu] = process.argv.slice(2);
  if (!['buduj', 'sprawdz', 'budzety'].includes(polecenie) || !korzen || !plikManifestu) {
    console.error('użycie: manifest.mjs buduj|sprawdz|budzety <katalog mediów> <plik manifestu>');
    process.exit(2);
  }
  if (polecenie === 'buduj') {
    const pliki = await zbierz(korzen);
    await writeFile(plikManifestu, `${JSON.stringify({ algorytm: 'sha256', pliki }, null, 1)}\n`);
    console.log(`zapisano ${pliki.length} plików`);
    return;
  }
  const manifest = JSON.parse(await readFile(plikManifestu, 'utf8'));
  if (polecenie === 'sprawdz') {
    const bledy = await zweryfikuj(korzen, manifest);
    bledy.forEach((blad) => console.error(blad));
    console.log(bledy.length === 0 ? `zgodne sumy: ${manifest.pliki.length}` : `błędy: ${bledy.length}`);
    process.exit(bledy.length === 0 ? 0 : 1);
  }
  const lista = przekroczenia(manifest.pliki);
  lista.forEach((p) => console.error(`${p.rodzaj} ${p.sciezka}: ${p.rozmiar} B > ${p.limit} B`));
  console.log(lista.length === 0 ? 'limity rozmiaru mediów spełnione' : `przekroczenia limitów rozmiaru mediów: ${lista.length}`);
  process.exit(lista.length === 0 ? 0 : 1);
}

if (import.meta.url === `file://${process.argv[1]}`) await main();
