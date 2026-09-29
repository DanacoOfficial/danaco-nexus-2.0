import { describe, expect, it } from 'vitest';
import { encodeIco } from '../src/ico.ts';
import { encodeIcns, ICNS_TYPES } from '../src/icns.ts';
import { pngSize, renderPng } from '../src/raster.ts';
import { embedSvg, readViewBox } from '../src/svg.ts';

const square =
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><rect width="10" height="10" fill="#4f3fe0"/></svg>';

describe('renderPng', () => {
  it('renderuje PNG o zadanej szerokości', () => {
    expect(pngSize(renderPng(square, 48))).toEqual({ width: 48, height: 48 });
  });
  it('odrzuca niepoprawną szerokość', () => {
    expect(() => renderPng(square, 0)).toThrow('dodatnią liczbą całkowitą');
    expect(() => renderPng(square, 1.5)).toThrow('dodatnią liczbą całkowitą');
  });
  it('rozpoznaje brak sygnatury PNG', () => {
    expect(() => pngSize(Buffer.from('GIF89a-not-a-png-file-at-all'))).toThrow(
      'To nie jest plik PNG',
    );
  });
});

describe('encodeIco', () => {
  it('zapisuje katalog ikon z przesunięciami do danych PNG i rozmiarem 256 jako 0', () => {
    const small = renderPng(square, 16);
    const large = renderPng(square, 256);
    const ico = encodeIco([small, large]);
    expect(ico.readUInt16LE(2)).toBe(1);
    expect(ico.readUInt16LE(4)).toBe(2);
    expect(ico.readUInt8(6)).toBe(16);
    expect(ico.readUInt8(6 + 16)).toBe(0);
    const firstOffset = ico.readUInt32LE(6 + 12);
    expect(firstOffset).toBe(6 + 32);
    expect(ico.subarray(firstOffset, firstOffset + small.length).equals(small)).toBe(true);
    const secondOffset = ico.readUInt32LE(6 + 16 + 12);
    expect(secondOffset).toBe(firstOffset + small.length);
    expect(ico.length).toBe(secondOffset + large.length);
  });
  it('odrzuca pustą listę i obrazy większe niż 256 px', () => {
    expect(() => encodeIco([])).toThrow('co najmniej jednego');
    expect(() => encodeIco([renderPng(square, 257)])).toThrow('przekracza 256');
  });
});

describe('encodeIcns', () => {
  it('składa bloki z długościami obejmującymi nagłówki', () => {
    const png16 = renderPng(square, 16);
    const png32 = renderPng(square, 32);
    const icns = encodeIcns([
      { type: 'icp4', png: png16 },
      { type: 'ic11', png: png32 },
    ]);
    expect(icns.subarray(0, 4).toString('ascii')).toBe('icns');
    expect(icns.readUInt32BE(4)).toBe(icns.length);
    expect(icns.subarray(8, 12).toString('ascii')).toBe('icp4');
    expect(icns.readUInt32BE(12)).toBe(png16.length + 8);
    const second = 8 + png16.length + 8;
    expect(icns.subarray(second, second + 4).toString('ascii')).toBe('ic11');
  });
  it('wymaga rozmiaru zgodnego z typem', () => {
    expect(() => encodeIcns([{ type: 'ic10', png: renderPng(square, 512) }])).toThrow(
      'ic10 wymaga 1024',
    );
    expect(() => encodeIcns([])).toThrow('co najmniej jednego');
    expect(ICNS_TYPES.ic10).toBe(1024);
  });
});

describe('svg', () => {
  it('odczytuje viewBox', () => {
    expect(readViewBox(square)).toEqual([0, 0, 10, 10]);
    expect(() => readViewBox('<svg></svg>')).toThrow('nie ma atrybutu viewBox');
    expect(() => readViewBox('<svg viewBox="0 0 10"></svg>')).toThrow('Nieprawidłowy viewBox');
  });
  it('osadza SVG ze skalą i unikalnymi identyfikatorami', () => {
    const withGradient =
      '<svg viewBox="0 0 100 50"><defs><linearGradient id="g"/></defs><rect fill="url(#g)"/></svg>';
    const embedded = embedSvg(withGradient, 'p', 5, 6, 50);
    expect(embedded).toContain('translate(5 6) scale(0.5) translate(0 0)');
    expect(embedded).toContain('id="p-g"');
    expect(embedded).toContain('url(#p-g)');
    expect(embedded).not.toContain('<svg');
  });
});
