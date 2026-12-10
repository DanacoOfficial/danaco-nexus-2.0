// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/tests/upload.test.ts
// Responsibility:   Implements upload.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from 'vitest';
import { CAPABILITIES } from '../src/types.ts';
import { scriptedServer, session } from './test-support/server.ts';
import {
  bytesSource,
  type LedgerEntry,
  type UploadLedger,
  uploadFile,
  UploadTooLargeError,
  type UploadProgress,
} from '../src/upload.ts';

const blobSession = () => session({ [CAPABILITIES.blob]: {} });
const noSleep = () => Promise.resolve();

function file(size: number, name = 'duzy.bin'): Blob & { name: string; lastModified: number } {
  return Object.assign(new Blob([new Uint8Array(size)], { type: 'application/pdf' }), {
    name,
    lastModified: 1,
  });
}

function memoryLedger(): UploadLedger & { entries: Map<string, LedgerEntry> } {
  const entries = new Map<string, LedgerEntry>();
  return {
    entries,
    get: (key) => Promise.resolve(entries.get(key) ?? null),
    set: (key, entry) => {
      entries.set(key, structuredClone(entry));
      return Promise.resolve();
    },
    delete: (key) => {
      entries.delete(key);
      return Promise.resolve();
    },
  };
}

describe('uploading a file', () => {
  it('sends a small file in one request and reports it', async () => {
    const server = scriptedServer({});
    const progress: UploadProgress[] = [];
    const stored = await uploadFile(server.client, 'a1', file(10), {
      onProgress: (entry) => progress.push(entry),
    });
    expect(stored).toMatchObject({ blobId: 'blob-1', size: 10 });
    expect(progress).toEqual([
      { loaded: 0, total: 10, chunk: 0, chunks: 1 },
      { loaded: 10, total: 10, chunk: 1, chunks: 1 },
    ]);
  });

  it('refuses a file above the limit of the server', async () => {
    const server = scriptedServer({}, { session: session({}, 5) });
    const error = await uploadFile(server.client, 'a1', file(10)).catch((caught: unknown) => caught);
    expect(error).toBeInstanceOf(UploadTooLargeError);
    expect(error).toMatchObject({ limit: 5, size: 10 });
    expect(server.uploads).toHaveLength(0);
  });

  it('sends a large file in chunks and joins them on the server', async () => {
    const server = scriptedServer(
      { 'Blob/upload': () => ({ created: { whole: { id: 'joined', type: 'application/pdf', size: 25 } } }) },
      { session: blobSession() },
    );
    const progress: number[] = [];
    const stored = await uploadFile(server.client, 'a1', file(25), {
      chunkSize: 10,
      onProgress: (entry) => progress.push(entry.loaded),
    });
    expect(stored).toEqual({ blobId: 'joined', type: 'application/pdf', size: 25 });
    expect(server.uploads.map((blob) => blob.size)).toEqual([10, 10, 5]);
    expect(progress).toEqual([0, 10, 20, 25]);
    expect(server.calls[0]).toMatchObject({
      name: 'Blob/upload',
      args: {
        create: { whole: { data: [{ blobId: 'blob-1' }, { blobId: 'blob-2' }, { blobId: 'blob-3' }] } },
      },
    });
    expect(server.calls[0]?.using).toContain(CAPABILITIES.blob);
  });

  it('retries a chunk after a network failure, and continues an interrupted upload from the ledger', async () => {
    const ledger = memoryLedger();
    const methods = {
      'Blob/upload': () => ({ created: { whole: { id: 'joined', type: 'application/pdf', size: 25 } } }),
    };
    let failures = 0;
    const flaky = scriptedServer(methods, {
      session: blobSession(),
      upload: (index) => {
        if (index === 1 && failures < 5) {
          failures += 1;
          throw new TypeError('connection lost');
        }
        return null;
      },
    });
    await expect(
      uploadFile(flaky.client, 'a1', file(25), { chunkSize: 10, attempts: 2, ledger, sleep: noSleep }),
    ).rejects.toThrow('unreachable');
    expect([...ledger.entries.values()][0]?.blobIds).toEqual(['blob-1']);

    const healthy = scriptedServer(methods, { session: blobSession() });
    const stored = await uploadFile(healthy.client, 'a1', file(25), {
      chunkSize: 10,
      ledger,
      sleep: noSleep,
    });
    expect(stored.blobId).toBe('joined');
    expect(healthy.uploads.map((blob) => blob.size)).toEqual([10, 5]);
    expect(ledger.entries.size).toBe(0);
  });

  it('starts over once when the stored chunks have expired on the server', async () => {
    const ledger = memoryLedger();
    let attempts = 0;
    const server = scriptedServer(
      {
        'Blob/upload': () => {
          attempts += 1;
          return attempts === 1
            ? { created: null, notCreated: { whole: { type: 'blobNotFound' } } }
            : { created: { whole: { id: 'joined', type: 'application/pdf', size: 15 } } };
        },
      },
      { session: blobSession() },
    );
    const stored = await uploadFile(server.client, 'a1', file(15), { chunkSize: 10, ledger, sleep: noSleep });
    expect(stored.blobId).toBe('joined');
    expect(server.uploads).toHaveLength(4);
  });

  it('gives up when the server cannot join the chunks for another reason', async () => {
    const server = scriptedServer(
      { 'Blob/upload': () => ({ created: null, notCreated: { whole: { type: 'forbidden' } } }) },
      { session: blobSession() },
    );
    await expect(uploadFile(server.client, 'a1', file(15), { chunkSize: 10 })).rejects.toThrow('forbidden');
  });

  it('falls back to one request when the server has no Blob/upload method', async () => {
    const server = scriptedServer({}, { session: blobSession() });
    const stored = await uploadFile(server.client, 'a1', file(15), { chunkSize: 10, ledger: memoryLedger() });
    expect(stored.size).toBe(15);
    expect(server.uploads.map((blob) => blob.size)).toEqual([10, 5, 15]);
  });

  it('stops when the signal is aborted', async () => {
    const server = scriptedServer({});
    const controller = new AbortController();
    controller.abort();
    await expect(uploadFile(server.client, 'a1', file(5), { signal: controller.signal })).rejects.toThrow();
  });

  describe('from bytes in memory (the phone app)', () => {
    const sizeOf = (body: unknown) => (body as Uint8Array).byteLength;

    it('sends a small file whole', async () => {
      const server = scriptedServer({});
      const stored = await uploadFile(server.client, 'a1', bytesSource(new Uint8Array(10), { name: 'a.pdf', type: 'application/pdf' }));
      expect(stored.size).toBe(10);
      expect(server.uploads.map(sizeOf)).toEqual([10]);
    });

    it('sends a big file in chunks and has the server join them', async () => {
      const server = scriptedServer(
        { 'Blob/upload': () => ({ created: { whole: { id: 'joined', type: 'application/pdf', size: 25 } }, notCreated: null }) },
        { session: blobSession() },
      );
      const stored = await uploadFile(server.client, 'a1', bytesSource(new Uint8Array(25), { name: 'a.pdf', type: 'application/pdf' }), {
        chunkSize: 10,
        ledger: memoryLedger(),
        sleep: noSleep,
      });
      expect(stored).toMatchObject({ blobId: 'joined', size: 25 });
      expect(server.uploads.map(sizeOf)).toEqual([10, 10, 5]);
    });

    it('refuses a file above the limit of the server', async () => {
      const server = scriptedServer({}, { session: session({}, 5) });
      await expect(
        uploadFile(server.client, 'a1', bytesSource(new Uint8Array(10), { name: 'a', type: 'text/plain' })),
      ).rejects.toBeInstanceOf(UploadTooLargeError);
    });
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
