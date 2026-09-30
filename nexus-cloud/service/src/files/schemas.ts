import type { FastifyReply } from 'fastify';
import { z } from 'zod';
import type { Download } from './versions.service.js';

export const idParam = z.uuid();

export const nodeSchema = z.object({
  id: z.uuid(),
  parentId: z.uuid().nullable(),
  name: z.string(),
  kind: z.enum(['folder', 'file']),
  size: z.number().int(),
  contentType: z.string().nullable(),
  trashedAt: z.iso.datetime().nullable(),
  createdAt: z.iso.datetime(),
  updatedAt: z.iso.datetime(),
});
export const nodeListSchema = z.object({ items: z.array(nodeSchema) });

export const versionSchema = z.object({
  id: z.uuid(),
  size: z.number().int(),
  sha256: z.string(),
  contentType: z.string(),
  scanStatus: z.enum(['pending', 'clean', 'infected', 'error']),
  current: z.boolean(),
  expiresAt: z.iso.datetime().nullable(),
  createdAt: z.iso.datetime(),
});
export const versionListSchema = z.object({ items: z.array(versionSchema) });

export const uploadSchema = z.object({
  id: z.uuid(),
  name: z.string(),
  size: z.number().int(),
  partSize: z.number().int(),
  partCount: z.number().int(),
  receivedParts: z.array(z.number().int()),
  status: z.enum(['open', 'completing', 'completed', 'aborted']),
  expiresAt: z.iso.datetime(),
});

const contentType = z
  .string()
  .max(255)
  .regex(/^[\w.+-]+\/[\w.+-]+$/, 'Nieprawidłowy typ MIME');

export const createUploadRequest = z.object({
  parentId: z.uuid().nullable().default(null),
  name: z.string().min(1).max(255),
  size: z.number().int().min(0),
  contentType: contentType.default('application/octet-stream'),
  targetNodeId: z.uuid().optional(),
});

/** Wysyłka treści pliku z nagłówkami pobierania; `Range` → 206 z `Content-Range`. */
export async function sendDownload(reply: FastifyReply, download: Download): Promise<void> {
  const name = encodeURIComponent(download.fileName);
  reply
    .header('content-type', download.contentType)
    .header('content-disposition', `attachment; filename*=UTF-8''${name}`)
    .header('accept-ranges', 'bytes')
    .header('etag', `"${download.sha256}"`)
    .header('x-content-type-options', 'nosniff')
    .header('cache-control', 'private, no-store');
  if (download.range === undefined) {
    reply.header('content-length', String(download.size));
  } else {
    reply
      .status(206)
      .header(
        'content-range',
        `bytes ${download.range.start}-${download.range.end}/${download.size}`,
      )
      .header('content-length', String(download.range.end - download.range.start + 1));
  }
  await reply.send(download.body);
}
