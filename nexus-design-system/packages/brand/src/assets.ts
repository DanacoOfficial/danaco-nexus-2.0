import { encodeIcns, ICNS_TYPES, type IcnsType } from './icns.ts';
import { encodeIco } from './ico.ts';
import { macosIconSvg } from './macos-icon.ts';
import { lockupSvg, splashSvg } from './compose.ts';
import { renderPng } from './raster.ts';
import { embedSvg } from './svg.ts';

export interface BrandSources {
  /** Sygnet pełnobarwny; kafel Laguna nie zależy od motywu (motyw zmienia wyłącznie barwy napisu). */
  readonly symbol: string;
  /** Rysunek sygnetu na siatce 16 px — dla rastrów do 24 px włącznie. */
  readonly symbolSmall: string;
  readonly symbolMono: string;
  readonly glyph: string;
}

export interface Asset {
  readonly path: string;
  readonly content: Buffer | string;
}

export const APP_ID = 'pl.danaco.NexusOne';
export const LINUX_ICON_NAME = 'nexus-one';
const TAGLINE = 'Przeglądarka, która łączy Twoje urządzenia';

const SMALL_SYMBOL_MAX_SIZE = 24;
const FAVICON_PNG_SIZES = [16, 32, 48, 64, 96, 128, 180, 192, 256, 384, 512];
const WINDOWS_ICO_SIZES = [16, 20, 24, 32, 40, 48, 64, 256];
const LINUX_HICOLOR_SIZES = [16, 22, 24, 32, 48, 64, 128, 256, 512];

/** Umieszcza sygnet na przezroczystym płótnie z marginesem (kafelki i ekran powitalny Microsoft Store). */
function paddedSvg(symbol: string, width: number, height: number, symbolRatio: number): string {
  const size = Math.round(Math.min(width, height) * symbolRatio);
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${height}">${embedSvg(
    symbol,
    'pad',
    Math.round((width - size) / 2),
    Math.round((height - size) / 2),
    size,
  )}</svg>`;
}

function desktopEntry(): string {
  return `[Desktop Entry]
Version=1.0
Name=Nexus One
GenericName=Web Browser
GenericName[pl]=Przeglądarka internetowa
Comment=Access the Internet
Comment[pl]=Dostęp do internetu
Exec=/usr/bin/nexus-one %U
StartupNotify=true
StartupWMClass=nexus-one
Terminal=false
Icon=${LINUX_ICON_NAME}
Type=Application
Categories=Network;WebBrowser;
MimeType=application/pdf;application/xhtml+xml;text/html;text/xml;x-scheme-handler/http;x-scheme-handler/https;
Actions=new-window;new-private-window;

[Desktop Action new-window]
Name=New Window
Name[pl]=Nowe okno
Exec=/usr/bin/nexus-one

[Desktop Action new-private-window]
Name=New InPrivate Window
Name[pl]=Nowe okno prywatne
Exec=/usr/bin/nexus-one --incognito
`;
}

function flathubMetainfo(): string {
  return `<?xml version="1.0" encoding="UTF-8"?>
<component type="desktop-application">
  <id>${APP_ID}</id>
  <metadata_license>CC0-1.0</metadata_license>
  <project_license>LicenseRef-proprietary</project_license>
  <name>Nexus One</name>
  <summary>Fast and private web browser with encrypted sync</summary>
  <summary xml:lang="pl">Szybka i prywatna przeglądarka z szyfrowaną synchronizacją</summary>
  <developer id="pl.danaco"><name>Danaco</name></developer>
  <launchable type="desktop-id">${APP_ID}.desktop</launchable>
  <branding>
    <color type="primary" scheme_preference="light">#fde7ef</color>
    <color type="primary" scheme_preference="dark">#2a1f5c</color>
  </branding>
  <content_rating type="oars-1.1"/>
  <url type="homepage">https://nexus-one.danaco.pl</url>
  <releases>
    <release version="1.0.0" date="2026-09-29"/>
  </releases>
</component>
`;
}

export function buildAssetPlan(sources: BrandSources): Asset[] {
  const assets: Asset[] = [];
  const png = (svg: string, size: number): Buffer => renderPng(svg, size);
  const icon = (size: number): Buffer =>
    renderPng(size <= SMALL_SYMBOL_MAX_SIZE ? sources.symbolSmall : sources.symbol, size);

  assets.push(
    { path: 'logo/symbol.svg', content: sources.symbol },
    { path: 'logo/symbol-16.svg', content: sources.symbolSmall },
    { path: 'logo/symbol-mono.svg', content: sources.symbolMono },
    { path: 'logo/glyph-mono.svg', content: sources.glyph },
  );
  for (const theme of ['light', 'dark'] as const) {
    const lockup = lockupSvg(sources.symbol, theme);
    assets.push({ path: `logo/lockup-${theme}.svg`, content: lockup });
    assets.push({ path: `logo/lockup-${theme}.png`, content: png(lockup, 1200) });
  }

  assets.push({ path: 'favicon/favicon.svg', content: sources.symbol });
  for (const size of FAVICON_PNG_SIZES) {
    assets.push({ path: `favicon/favicon-${size}.png`, content: icon(size) });
  }
  assets.push({
    path: 'favicon/favicon.ico',
    content: encodeIco([16, 32, 48].map((size) => icon(size))),
  });

  assets.push({
    path: 'windows/app.ico',
    content: encodeIco(WINDOWS_ICO_SIZES.map((size) => icon(size))),
  });

  const macSvg = macosIconSvg(sources.symbol);
  assets.push({ path: 'macos/AppIcon.svg', content: macSvg });
  assets.push({ path: 'macos/AppIcon-1024.png', content: png(macSvg, 1024) });
  assets.push({
    path: 'macos/AppIcon.icns',
    content: encodeIcns(
      (Object.keys(ICNS_TYPES) as IcnsType[]).map((type) => ({
        type,
        png: png(macSvg, ICNS_TYPES[type]),
      })),
    ),
  });

  for (const size of LINUX_HICOLOR_SIZES) {
    assets.push({
      path: `linux/hicolor/${size}x${size}/apps/${LINUX_ICON_NAME}.png`,
      content: icon(size),
    });
  }
  assets.push({
    path: `linux/hicolor/scalable/apps/${LINUX_ICON_NAME}.svg`,
    content: sources.symbol,
  });
  assets.push({
    path: `linux/hicolor/symbolic/apps/${LINUX_ICON_NAME}-symbolic.svg`,
    content: sources.glyph.replace(/currentColor/g, '#241f31'),
  });
  assets.push({ path: `linux/${LINUX_ICON_NAME}.desktop`, content: desktopEntry() });

  const { symbol } = sources;
  for (const theme of ['light', 'dark'] as const) {
    for (const [width, height] of [
      [1920, 1080],
      [1280, 720],
    ] as const) {
      assets.push({
        path: `splash/splash-${theme}-${width}x${height}.png`,
        content: png(splashSvg(symbol, width, height, theme), width),
      });
    }
    assets.push({
      path: `banners/og-image-${theme}.png`,
      content: png(splashSvg(symbol, 1200, 630, theme, TAGLINE), 1200),
    });
    assets.push({
      path: `banners/social-header-${theme}.png`,
      content: png(splashSvg(symbol, 1500, 500, theme, TAGLINE), 1500),
    });
  }

  const microsoftTiles: ReadonlyArray<[string, number, number, number]> = [
    ['StoreLogo', 50, 50, 1],
    ['Square44x44Logo', 44, 44, 1],
    ['Square71x71Logo', 71, 71, 0.8],
    ['Square150x150Logo', 150, 150, 0.6],
    ['Square310x310Logo', 310, 310, 0.5],
    ['Wide310x150Logo', 310, 150, 0.6],
    ['SplashScreen', 620, 300, 0.5],
  ];
  for (const [name, width, height, ratio] of microsoftTiles) {
    for (const scale of [100, 200]) {
      const factor = scale / 100;
      assets.push({
        path: `stores/microsoft/${name}.scale-${scale}.png`,
        content: png(paddedSvg(sources.symbol, width, height, ratio), Math.round(width * factor)),
      });
    }
  }

  assets.push({ path: 'stores/mac-app-store/AppIcon-1024.png', content: png(macSvg, 1024) });
  assets.push({ path: `stores/flathub/${APP_ID}.metainfo.xml`, content: flathubMetainfo() });
  for (const size of [64, 128, 256]) {
    assets.push({
      path: `stores/flathub/icons/${size}x${size}/${APP_ID}.png`,
      content: icon(size),
    });
  }
  assets.push({ path: 'stores/snap/gui/nexus-one.png', content: icon(256) });
  assets.push({
    path: 'stores/snap/gui/nexus-one.desktop',
    content: desktopEntry().replace('Icon=nexus-one', 'Icon=${SNAP}/meta/gui/nexus-one.png'),
  });

  return assets;
}
