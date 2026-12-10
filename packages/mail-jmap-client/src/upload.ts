// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/src/upload.ts
// Responsibility:   Implements upload.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { JmapClient } from './client.ts';
import { JmapMethodError, JmapNetworkError } from './errors.ts';
import { CAPABILITIES, type Id } from './types.ts';

export interface UploadProgress {
  /** Bytes the server has stored so far. */
  loaded: number;
  total: number;
  /** Chunks stored and chunks in all (1 of 1 for a file sent in one piece). */
  chunk: number;
  chunks: number;
}

/** Chunks already stored for a file, so an interrupted upload continues instead of starting over. */
export interface LedgerEntry {
  chunkSize: number;
  blobIds: Id[];
}

export interface UploadLedger {
  get(key: string): Promise<LedgerEntry | null>;
  set(key: string, entry: LedgerEntry): Promise<void>;
  delete(key: string): Promise<void>;
}

export interface UploadOptions {
  /** Bytes per chunk; files at most this big are sent in one request. */
  chunkSize?: number;
  /** Attempts per chunk before the upload fails (the next call continues from that chunk). */
  attempts?: number;
  signal?: AbortSignal;
  onProgress?: (progress: UploadProgress) => void;
  ledger?: UploadLedger;
  /** Pause between attempts; injectable for tests. */
  sleep?: (milliseconds: number) => Promise<void>;
}

export interface UploadedBlob {
  blobId: Id;
  type: string;
  size: number;
}

export const DEFAULT_CHUNK_SIZE = 4 * 1024 * 1024;

/** The server's limit for one upload is below the size of the file. */
export class UploadTooLargeError extends Error {
  constructor(
    readonly limit: number,
    readonly size: number,
  ) {
    super(`File of ${String(size)} bytes exceeds the upload limit of ${String(limit)} bytes`);
    this.name = 'UploadTooLargeError';
  }
}

/**
 * What {@link uploadFile} reads: a `File` or `Blob` of a browser, or bytes held in memory ({@link bytesSource}), as in
 * the phone app, where a picked file is read into memory and no `File` exists.
 */
export interface UploadSource {
  readonly size: number;
  readonly type: string;
  readonly name?: string | undefined;
  readonly lastModified?: number | undefined;
  slice(start: number, end: number, type?: string): Blob | Uint8Array;
}

/**
 * Bytes in memory as an upload source. Each chunk is a copy of its part (4 MB at a time), not a view of the whole memory:
 * the networking of a phone may send the memory under a view from its start, ignoring the offset of the view.
 */
export function bytesSource(bytes: Uint8Array, details: { name: string; type: string }): UploadSource {
  return {
    size: bytes.byteLength,
    type: details.type,
    name: details.name,
    slice: (start, end) => bytes.slice(start, end),
  };
}

const pause = (milliseconds: number) => new Promise<void>((resolve) => setTimeout(resolve, milliseconds));

function describe(file: UploadSource, accountId: Id, chunkSize: number): string {
  return [accountId, file.name ?? '', file.size, file.lastModified ?? 0, chunkSize].join(':');
}

/**
 * Uploads a file in one request, or in chunks joined by the server (`Blob/upload`, RFC 9404).
 * A lost connection costs one chunk; the same file uploaded again continues after the last stored
 * chunk. Without the blob extension the whole file goes in one request.
 */
export async function uploadFile(
  client: JmapClient,
  accountId: Id,
  file: UploadSource,
  options: UploadOptions = {},
): Promise<UploadedBlob> {
  const chunkSize = options.chunkSize ?? DEFAULT_CHUNK_SIZE;
  const attempts = options.attempts ?? 3;
  const sleep = options.sleep ?? pause;
  const type = file.type || 'application/octet-stream';
  const session = await client.connect();
  const limit = session.capabilities[CAPABILITIES.core].maxSizeUpload;
  if (limit > 0 && file.size > limit) throw new UploadTooLargeError(limit, file.size);
  const report = (loaded: number, chunk: number, chunks: number) => {
    options.onProgress?.({ loaded, total: file.size, chunk, chunks });
  };

  const send = async (data: Blob | Uint8Array): Promise<UploadedBlob> => {
    for (let attempt = 1; ; attempt += 1) {
      options.signal?.throwIfAborted();
      try {
        return await client.upload(accountId, data, type, options.signal);
      } catch (error) {
        if (!(error instanceof JmapNetworkError) || attempt >= attempts) throw error;
        await sleep(500 * 2 ** (attempt - 1));
      }
    }
  };

  const joins = CAPABILITIES.blob in session.capabilities;
  if (file.size <= chunkSize || !joins) {
    report(0, 0, 1);
    const stored = await send(file.slice(0, file.size, type));
    report(file.size, 1, 1);
    return stored;
  }

  const chunks = Math.ceil(file.size / chunkSize);
  const key = describe(file, accountId, chunkSize);
  for (let round = 0; round < 2; round += 1) {
    const entry = (await options.ledger?.get(key)) ?? { chunkSize, blobIds: [] };
    report(Math.min(file.size, entry.blobIds.length * chunkSize), entry.blobIds.length, chunks);
    for (let index = entry.blobIds.length; index < chunks; index += 1) {
      const stored = await send(file.slice(index * chunkSize, (index + 1) * chunkSize, type));
      entry.blobIds.push(stored.blobId);
      await options.ledger?.set(key, entry);
      report(Math.min(file.size, (index + 1) * chunkSize), index + 1, chunks);
    }
    try {
      const joined = await client.call<{
        created: Record<string, { id: Id; type: string; size: number }> | null;
        notCreated: Record<string, { type: string }> | null;
      }>(
        'Blob/upload',
        { accountId, create: { whole: { data: entry.blobIds.map((blobId) => ({ blobId })), type } } },
        [CAPABILITIES.core, CAPABILITIES.blob],
      );
      const created = joined.created?.['whole'];
      if (created) {
        await options.ledger?.delete(key);
        return { blobId: created.id, type, size: created.size };
      }
      // Chunks the server already discarded (blobs expire): forget them and start over once.
      if (joined.notCreated?.['whole']?.type !== 'blobNotFound' || round > 0)
        throw new Error(`Upload not assembled: ${joined.notCreated?.['whole']?.type ?? 'unknown'}`);
    } catch (error) {
      if (error instanceof JmapMethodError && error.type === 'unknownMethod') {
        await options.ledger?.delete(key);
        const stored = await send(file.slice(0, file.size, type));
        report(file.size, 1, 1);
        return stored;
      }
      throw error;
    }
    await options.ledger?.delete(key);
  }
  throw new Error('Upload not assembled: chunks expired');
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
