import { copyFile, mkdir } from 'node:fs/promises';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

/** Favicon portalu z assetów @nexus/brand (ADR-0019) — kopia generowana przy budowie, poza gitem. */
const portalDir = join(dirname(fileURLToPath(import.meta.url)), '..');
const brandDir = dirname(createRequire(import.meta.url).resolve('@nexus/brand/package.json'));
await mkdir(join(portalDir, 'public'), { recursive: true });
await copyFile(
  join(brandDir, 'assets', 'favicon', 'favicon.svg'),
  join(portalDir, 'public', 'favicon.svg'),
);
