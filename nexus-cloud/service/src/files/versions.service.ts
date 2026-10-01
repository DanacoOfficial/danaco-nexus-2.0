import { Inject, Injectable } from '@nestjs/common';
import { and, desc, eq, isNotNull, lt, sql } from 'drizzle-orm';
import type { Readable } from 'node:stream';
import { DATABASE, type Database } from '../database/database.module.js';
import { fileVersions, nodes, storageUsage } from '../database/schema.js';
import { DomainError } from '../common/problem.js';
import { ObjectStorage } from '../storage/object-storage.js';
import { NodesService, type NodeRow } from './nodes.service.js';

type VersionRow = typeof fileVersions.$inferSelect;

const versionNotFound = () =>
  new DomainError('version_not_found', 404, 'Not Found', 'Nie znaleziono wersji pliku');
const rangeNotSatisfiable = (size: number) =>
  new DomainError(
    'range_not_satisfiable',
    416,
    'Range Not Satisfiable',
    'Zakres bajtów poza plikiem',
    { size },
  );

export interface Download {
  body: Readable;
  size: number;
  contentType: string;
  fileName: string;
  sha256: string;
  /** Ustawione przy odpowiedzi częściowej (206). */
  range: { start: number; end: number } | undefined;
}

/** Nagłówek `Range: bytes=a-b | a- | -n` → przedział domknięty; wiele przedziałów nie jest obsługiwane. */
export function parseRange(
  header: string | undefined,
  size: number,
): { start: number; end: number } | undefined {
  if (header === undefined) return undefined;
  const match = /^bytes=(\d*)-(\d*)$/.exec(header.trim());
  if (match === null || (match[1] === '' && match[2] === '')) throw rangeNotSatisfiable(size);
  let start: number;
  let end: number;
  if (match[1] === '') {
    start = Math.max(0, size - Number(match[2]));
    end = size - 1;
  } else {
    start = Number(match[1]);
    end = match[2] === '' ? size - 1 : Math.min(Number(match[2]), size - 1);
  }
  if (start > end || start >= size) throw rangeNotSatisfiable(size);
  return { start, end };
}

export function presentVersion(version: VersionRow, currentId: string | null) {
  return {
    id: version.id,
    size: version.size,
    sha256: version.sha256,
    contentType: version.contentType,
    scanStatus: version.scanStatus,
    current: version.id === currentId,
    expiresAt: version.expiresAt?.toISOString() ?? null,
    createdAt: version.createdAt.toISOString(),
  };
}

@Injectable()
export class VersionsService {
  constructor(
    @Inject(DATABASE) private readonly db: Database,
    private readonly storage: ObjectStorage,
    private readonly nodes: NodesService,
  ) {}

  private async file(ownerId: string, nodeId: string): Promise<NodeRow> {
    const node = await this.nodes.get(ownerId, nodeId);
    if (node.kind !== 'file')
      throw new DomainError('not_a_file', 409, 'Conflict', 'Element nie jest plikiem');
    return node;
  }

  async list(ownerId: string, nodeId: string) {
    const node = await this.file(ownerId, nodeId);
    const rows = await this.db
      .select()
      .from(fileVersions)
      .where(and(eq(fileVersions.nodeId, nodeId), eq(fileVersions.scanStatus, 'clean')))
      .orderBy(desc(fileVersions.createdAt));
    return rows.map((row) => presentVersion(row, node.currentVersionId));
  }

  private async version(nodeId: string, versionId: string): Promise<VersionRow> {
    const [row] = await this.db
      .select()
      .from(fileVersions)
      .where(
        and(
          eq(fileVersions.id, versionId),
          eq(fileVersions.nodeId, nodeId),
          eq(fileVersions.scanStatus, 'clean'),
        ),
      );
    if (row === undefined) throw versionNotFound();
    return row;
  }

  /** Przywrócenie wersji: staje się bieżącą, dotychczasowa bieżąca przechodzi do historii. */
  async restore(ownerId: string, nodeId: string, versionId: string, retentionDays: number) {
    const node = await this.file(ownerId, nodeId);
    const target = await this.version(nodeId, versionId);
    await this.db.transaction(async (tx) => {
      if (node.currentVersionId !== null && node.currentVersionId !== versionId) {
        await tx
          .update(fileVersions)
          .set({ expiresAt: new Date(Date.now() + retentionDays * 24 * 3600 * 1000) })
          .where(eq(fileVersions.id, node.currentVersionId));
      }
      await tx.update(fileVersions).set({ expiresAt: null }).where(eq(fileVersions.id, versionId));
      await tx
        .update(nodes)
        .set({
          currentVersionId: versionId,
          size: target.size,
          contentType: target.contentType,
          updatedAt: new Date(),
        })
        .where(eq(nodes.id, nodeId));
    });
    return this.list(ownerId, nodeId);
  }

  /** Pobranie wersji (domyślnie bieżącej) węzła, który już przeszedł kontrolę dostępu. */
  async openNode(
    node: NodeRow,
    versionId: string | undefined,
    rangeHeader: string | undefined,
  ): Promise<Download> {
    if (node.kind !== 'file')
      throw new DomainError('not_a_file', 409, 'Conflict', 'Element nie jest plikiem');
    const id = versionId ?? node.currentVersionId;
    if (id === null) throw versionNotFound();
    const version = await this.version(node.id, id);
    const range = parseRange(rangeHeader, version.size);
    const object = await this.storage.get(
      version.objectKey,
      range === undefined ? undefined : `bytes=${range.start}-${range.end}`,
    );
    return {
      body: object.body,
      size: version.size,
      contentType: version.contentType,
      fileName: node.name,
      sha256: version.sha256,
      range,
    };
  }

  async download(
    ownerId: string,
    nodeId: string,
    versionId: string | undefined,
    rangeHeader: string | undefined,
  ) {
    return this.openNode(await this.file(ownerId, nodeId), versionId, rangeHeader);
  }

  /** Zadanie cykliczne: usunięcie wersji historycznych po okresie przechowywania i ślady po infekcjach. */
  async purgeExpired(now = new Date()): Promise<number> {
    const expired = await this.db
      .select({ version: fileVersions, ownerId: nodes.ownerId })
      .from(fileVersions)
      .innerJoin(nodes, eq(nodes.id, fileVersions.nodeId))
      .where(and(isNotNull(fileVersions.expiresAt), lt(fileVersions.expiresAt, now)));
    for (const { version, ownerId } of expired) {
      await this.db.transaction(async (tx) => {
        await tx.delete(fileVersions).where(eq(fileVersions.id, version.id));
        await tx
          .update(storageUsage)
          .set({ bytes: sql`greatest(${storageUsage.bytes} - ${version.size}, 0)` })
          .where(eq(storageUsage.ownerId, ownerId));
      });
      await this.storage.delete(version.objectKey);
    }
    return expired.length;
  }
}
