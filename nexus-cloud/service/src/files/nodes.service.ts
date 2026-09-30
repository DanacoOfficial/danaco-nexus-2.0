import { Inject, Injectable } from '@nestjs/common';
import { and, asc, eq, inArray, isNotNull, isNull, lt, sql } from 'drizzle-orm';
import { DATABASE, type Database } from '../database/database.module.js';
import { fileVersions, nodes, storageUsage } from '../database/schema.js';
import { newId } from '../common/ids.js';
import { DomainError } from '../common/problem.js';
import { ObjectStorage } from '../storage/object-storage.js';

export type NodeRow = typeof nodes.$inferSelect;

export const nodeNotFound = () =>
  new DomainError('node_not_found', 404, 'Not Found', 'Nie znaleziono pliku ani folderu');
const nameTaken = () =>
  new DomainError('name_taken', 409, 'Conflict', 'Element o tej nazwie już istnieje w folderze');
const invalidMove = () =>
  new DomainError(
    'invalid_move',
    409,
    'Conflict',
    'Nie można przenieść folderu do jego podfolderu',
  );

const UNIQUE_VIOLATION = '23505';

/** Nazwa elementu: bez separatorów ścieżek i znaków sterujących, nie „.” ani „..”. */
export function validateName(name: string): string {
  const trimmed = name.normalize('NFC').trim();
  if (
    trimmed === '' ||
    trimmed === '.' ||
    trimmed === '..' ||
    trimmed.length > 255 ||
    /[/\\]/.test(trimmed) ||
    [...trimmed].some((char) => char.charCodeAt(0) < 0x20)
  ) {
    throw new DomainError(
      'invalid_name',
      400,
      'Bad Request',
      'Nieprawidłowa nazwa pliku lub folderu',
    );
  }
  return trimmed;
}

export function isUniqueViolation(error: unknown): boolean {
  return (error as { cause?: { code?: string } }).cause?.code === UNIQUE_VIOLATION;
}

export function presentNode(row: NodeRow) {
  return {
    id: row.id,
    parentId: row.parentId,
    name: row.name,
    kind: row.kind,
    size: row.size,
    contentType: row.contentType,
    trashedAt: row.trashedAt?.toISOString() ?? null,
    createdAt: row.createdAt.toISOString(),
    updatedAt: row.updatedAt.toISOString(),
  };
}

@Injectable()
export class NodesService {
  constructor(
    @Inject(DATABASE) private readonly db: Database,
    private readonly storage: ObjectStorage,
  ) {}

  async get(
    ownerId: string,
    id: string,
    options: { allowTrashed?: boolean } = {},
  ): Promise<NodeRow> {
    const [row] = await this.db
      .select()
      .from(nodes)
      .where(and(eq(nodes.id, id), eq(nodes.ownerId, ownerId)));
    if (row === undefined || (row.trashedAt !== null && options.allowTrashed !== true))
      throw nodeNotFound();
    return row;
  }

  /** Folder docelowy (albo katalog główny dla `null`) musi należeć do właściciela i nie leżeć w koszu. */
  async assertFolder(ownerId: string, parentId: string | null): Promise<void> {
    if (parentId === null) return;
    const parent = await this.get(ownerId, parentId);
    if (parent.kind !== 'folder') {
      throw new DomainError('not_a_folder', 409, 'Conflict', 'Element docelowy nie jest folderem');
    }
  }

  async list(ownerId: string, parentId: string | null) {
    await this.assertFolder(ownerId, parentId);
    const rows = await this.db
      .select()
      .from(nodes)
      .where(
        and(
          eq(nodes.ownerId, ownerId),
          parentId === null ? isNull(nodes.parentId) : eq(nodes.parentId, parentId),
          isNull(nodes.trashedAt),
        ),
      )
      .orderBy(sql`${nodes.kind} desc`, asc(nodes.name));
    return rows.map(presentNode);
  }

  async createFolder(ownerId: string, parentId: string | null, name: string) {
    await this.assertFolder(ownerId, parentId);
    try {
      const [row] = await this.db
        .insert(nodes)
        .values({ id: newId(), ownerId, parentId, name: validateName(name), kind: 'folder' })
        .returning();
      return presentNode(row as NodeRow);
    } catch (error) {
      if (isUniqueViolation(error)) throw nameTaken();
      throw error;
    }
  }

  /** Identyfikatory elementu i wszystkich jego potomków (rekurencyjne CTE). */
  private async subtree(id: string): Promise<string[]> {
    const result = await this.db.execute<{ id: string }>(sql`
      with recursive tree as (
        select id from ${nodes} where id = ${id}
        union all
        select child.id from ${nodes} child join tree on child.parent_id = tree.id
      )
      select id from tree`);
    return result.rows.map((row) => row.id);
  }

  async update(
    ownerId: string,
    id: string,
    changes: { name?: string | undefined; parentId?: string | null | undefined },
  ) {
    const node = await this.get(ownerId, id);
    const parentId = changes.parentId === undefined ? node.parentId : changes.parentId;
    if (changes.parentId !== undefined) {
      await this.assertFolder(ownerId, parentId);
      if (parentId !== null && (await this.subtree(id)).includes(parentId)) throw invalidMove();
    }
    try {
      const [row] = await this.db
        .update(nodes)
        .set({
          parentId,
          name: changes.name === undefined ? node.name : validateName(changes.name),
          updatedAt: new Date(),
        })
        .where(eq(nodes.id, id))
        .returning();
      return presentNode(row as NodeRow);
    } catch (error) {
      if (isUniqueViolation(error)) throw nameTaken();
      throw error;
    }
  }

  /** Kosz: element z całym poddrzewem dostaje wspólny znacznik czasu — przywracane są razem. */
  async trash(ownerId: string, id: string): Promise<void> {
    await this.get(ownerId, id);
    const ids = await this.subtree(id);
    await this.db
      .update(nodes)
      .set({ trashedAt: new Date() })
      .where(and(inArray(nodes.id, ids), isNull(nodes.trashedAt)));
  }

  async restore(ownerId: string, id: string) {
    const node = await this.get(ownerId, id, { allowTrashed: true });
    if (node.trashedAt === null) return presentNode(node);
    if (node.parentId !== null) {
      const [parent] = await this.db.select().from(nodes).where(eq(nodes.id, node.parentId));
      if (parent?.trashedAt != null) {
        throw new DomainError(
          'parent_trashed',
          409,
          'Conflict',
          'Najpierw przywróć folder nadrzędny',
        );
      }
    }
    const ids = await this.subtree(id);
    try {
      await this.db
        .update(nodes)
        .set({ trashedAt: null, updatedAt: new Date() })
        .where(and(inArray(nodes.id, ids), eq(nodes.trashedAt, node.trashedAt)));
    } catch (error) {
      if (isUniqueViolation(error)) throw nameTaken();
      throw error;
    }
    return presentNode(await this.get(ownerId, id));
  }

  async listTrash(ownerId: string) {
    // Elementy przeniesione do kosza bezpośrednio (nie jako część kosza folderu nadrzędnego).
    const rows = await this.db.execute<{ id: string }>(sql`
      select node.id from ${nodes} node
      left join ${nodes} parent on parent.id = node.parent_id
      where node.owner_id = ${ownerId} and node.trashed_at is not null
        and (parent.id is null or parent.trashed_at is null or parent.trashed_at <> node.trashed_at)
      order by node.trashed_at desc`);
    if (rows.rows.length === 0) return [];
    const items = await this.db
      .select()
      .from(nodes)
      .where(
        inArray(
          nodes.id,
          rows.rows.map((row) => row.id),
        ),
      );
    return items
      .sort((left, right) => (right.trashedAt?.getTime() ?? 0) - (left.trashedAt?.getTime() ?? 0))
      .map(presentNode);
  }

  /** Trwałe usunięcie z poddrzewem: obiekty w magazynie, wiersze (kaskada) i zwolnienie miejsca. */
  async deletePermanently(ownerId: string, id: string): Promise<void> {
    await this.get(ownerId, id, { allowTrashed: true });
    const ids = await this.subtree(id);
    const versions = await this.db
      .select({ objectKey: fileVersions.objectKey, size: fileVersions.size })
      .from(fileVersions)
      .where(inArray(fileVersions.nodeId, ids));
    const freed = versions.reduce((total, version) => total + version.size, 0);
    await this.db.transaction(async (tx) => {
      await tx.delete(nodes).where(eq(nodes.id, id));
      await tx
        .update(storageUsage)
        .set({ bytes: sql`greatest(${storageUsage.bytes} - ${freed}, 0)` })
        .where(eq(storageUsage.ownerId, ownerId));
    });
    for (const version of versions) await this.storage.delete(version.objectKey);
  }

  /** Zadanie cykliczne: trwałe usunięcie elementów z kosza starszych niż okres przechowywania. */
  async purgeTrash(retentionDays: number, now = new Date()): Promise<number> {
    const cutoff = new Date(now.getTime() - retentionDays * 24 * 3600 * 1000);
    const expired = await this.db
      .select({
        id: nodes.id,
        ownerId: nodes.ownerId,
        parentId: nodes.parentId,
        trashedAt: nodes.trashedAt,
      })
      .from(nodes)
      .where(and(isNotNull(nodes.trashedAt), lt(nodes.trashedAt, cutoff)));
    const expiredIds = new Set(expired.map((row) => row.id));
    // Usuwane są korzenie przedawnionych poddrzew — potomkowie znikają kaskadowo.
    const roots = expired.filter((row) => row.parentId === null || !expiredIds.has(row.parentId));
    for (const root of roots) await this.deletePermanently(root.ownerId, root.id);
    return roots.length;
  }

  async usage(ownerId: string): Promise<number> {
    const [row] = await this.db
      .select()
      .from(storageUsage)
      .where(eq(storageUsage.ownerId, ownerId));
    return row?.bytes ?? 0;
  }
}
