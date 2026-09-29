import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { APP_ID, buildAssetPlan, type Asset } from '../src/assets.ts';
import { directionsMockupSvg, lockupSvg, splashSvg } from '../src/compose.ts';
import { macosIconSvg } from '../src/macos-icon.ts';
import { pngSize } from '../src/raster.ts';

const logoDir = join(import.meta.dirname, '..', 'src', 'logo', 'final');
const read = (name: string) => readFileSync(join(logoDir, name), 'utf8');
const sources = {
  symbol: read('symbol.svg'),
  symbolSmall: read('symbol-16.svg'),
  symbolMono: read('symbol-mono.svg'),
  glyph: read('symbol-monochrome-glyph.svg'),
};

describe('buildAssetPlan', () => {
  const plan = buildAssetPlan(sources);
  const byPath = new Map<string, Asset>(plan.map((asset) => [asset.path, asset]));
  const content = (path: string): Buffer | string => {
    const asset = byPath.get(path);
    if (asset === undefined) throw new Error(`Brak assetu ${path}`);
    return asset.content;
  };
  const size = (path: string) => pngSize(content(path) as Buffer);

  it('generuje komplet assetów platform i sklepów bez duplikatów ścieżek', () => {
    expect(byPath.size).toBe(plan.length);
    for (const path of [
      'favicon/favicon.ico',
      'favicon/favicon.svg',
      'windows/app.ico',
      'macos/AppIcon.icns',
      'linux/nexus-one.desktop',
      'linux/hicolor/scalable/apps/nexus-one.svg',
      'linux/hicolor/symbolic/apps/nexus-one-symbolic.svg',
      'stores/mac-app-store/AppIcon-1024.png',
      `stores/flathub/${APP_ID}.metainfo.xml`,
      'stores/snap/gui/nexus-one.png',
      'stores/microsoft/Wide310x150Logo.scale-200.png',
      'splash/splash-dark-1920x1080.png',
      'banners/og-image-light.png',
      'logo/lockup-dark.svg',
    ]) {
      expect(byPath.has(path), path).toBe(true);
    }
  });

  it('nadaje obrazom wymiary wymagane przez platformy', () => {
    expect(size('favicon/favicon-180.png')).toEqual({ width: 180, height: 180 });
    expect(size('linux/hicolor/512x512/apps/nexus-one.png')).toEqual({ width: 512, height: 512 });
    expect(size('stores/microsoft/Wide310x150Logo.scale-200.png')).toEqual({
      width: 620,
      height: 300,
    });
    expect(size('stores/microsoft/SplashScreen.scale-100.png')).toEqual({
      width: 620,
      height: 300,
    });
    expect(size('splash/splash-light-1280x720.png')).toEqual({ width: 1280, height: 720 });
    expect(size('banners/social-header-dark.png')).toEqual({ width: 1500, height: 500 });
    expect(size('macos/AppIcon-1024.png')).toEqual({ width: 1024, height: 1024 });
  });

  it('opisuje aplikację w .desktop i metainfo Flathub', () => {
    const desktop = content('linux/nexus-one.desktop') as string;
    expect(desktop).toContain('Icon=nexus-one');
    expect(desktop).toContain('x-scheme-handler/https');
    const snapDesktop = content('stores/snap/gui/nexus-one.desktop') as string;
    expect(snapDesktop).toContain('Icon=${SNAP}/meta/gui/nexus-one.png');
    expect(content(`stores/flathub/${APP_ID}.metainfo.xml`)).toContain(`<id>${APP_ID}</id>`);
    expect(content('linux/hicolor/symbolic/apps/nexus-one-symbolic.svg')).not.toContain(
      'currentColor',
    );
  });
});

describe('kompozycje', () => {
  it('logo poziome zawiera nazwę z escapowaniem', () => {
    expect(lockupSvg(sources.symbol, 'light', 'A & B')).toContain('> &amp; b</tspan>');
    expect(lockupSvg(sources.symbol, 'light', 'Solo')).not.toContain('font-weight="700"');
    const dark = lockupSvg(sources.symbol, 'dark');
    expect(dark).toContain('<tspan font-weight="500" fill="#9A9EA9">nexus</tspan>');
    expect(dark).toContain('<tspan font-weight="700" fill="#F9FAFE"> one</tspan>');
    expect(dark).toContain('letter-spacing="-1.4"');
  });
  it('ekran powitalny dodaje hasło tylko gdy podane', () => {
    expect(splashSvg(sources.symbol, 800, 600, 'light')).not.toContain('font-size="32"');
    expect(splashSvg(sources.symbol, 800, 600, 'light', 'Hasło')).toContain('>Hasło</text>');
  });
  it('ikona macOS mieści kafel 84 j. w kształcie 824 px siatki 1024 px', () => {
    expect(macosIconSvg(sources.symbol)).toContain(`translate(100 100) scale(${824 / 84})`);
  });
  it('makieta kierunków zawiera każdy kierunek w obu motywach', () => {
    const svg = directionsMockupSvg([
      { name: 'monogram', light: sources.symbol, dark: sources.symbol },
    ]);
    expect(svg).toContain('monogram · light');
    expect(svg).toContain('monogram · dark');
    expect(svg).toContain('Nowa karta');
  });
});
