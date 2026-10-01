import { Inject, Injectable } from '@nestjs/common';
import { and, desc, eq, isNull } from 'drizzle-orm';
import { DATABASE, type Database } from '../database/database.module.js';
import { backups, nodes } from '../database/schema.js';
import { newId } from '../common/ids.js';
import { DomainError } from '../common/problem.js';
import { NodesService, validateName } from '../files/nodes.service.js';
import { UploadsService } from '../files/uploads.service.js';
import type { Principal } from '../auth/auth.guard.js';

/** Folder techniczny w katalogu głównym konta, w którym leżą archiwa profili przeglądarki. */
export const BACKUP_FOLDER = '.nexus-backups';
/** Liczba archiwów przechowywanych na parę urządzenie/profil — starsze usuwane po nowym zapisie. */
export const BACKUPS_KEPT = 5;

type BackupRow = typeof backups.$inferSelect;

const present = (row: BackupRow, size: number) => ({
  id: row.id,
  deviceName: row.deviceName,
  profileName: row.profileName,
  nodeId: row.nodeId,
  size,
  createdAt: row.createdAt.toISOString(),
});

/**
 * Kopie zapasowe profilu Nexus One Browser: archiwum szyfrowane po stronie przeglądarki kluczem
 * pochodnym z hasła synchronizacji, przesyłane zwykłym uploadem wieloczęściowym, rejestrowane tutaj.
 */
@Injectable()
export class BackupsService {
  constructor(
    @Inject(DATABASE) private readonly db: Database,
    private readonly nodes: NodesService,
    private readonly uploads: UploadsService,
  ) {}

  private async folder(ownerId: string): Promise<string> {
    const [existing] = await this.db
      .select({ id: nodes.id })
      .from(nodes)
      .where(
        and(
          eq(nodes.ownerId, ownerId),
          isNull(nodes.parentId),
          eq(nodes.name, BACKUP_FOLDER),
          isNull(nodes.trashedAt),
        ),
      );
    if (existing !== undefined) return existing.id;
    return (await this.nodes.createFolder(ownerId, null, BACKUP_FOLDER)).id;
  }

  async begin(
    principal: Principal,
    input: { deviceName: string; profileName: string; size: number },
  ) {
    const deviceName = validateName(input.deviceName);
    const profileName = validateName(input.profileName);
    const parentId = await this.folder(principal.userId);
    const stamp = new Date().toISOString().replace(/[:.]/g, '-');
    return this.uploads.create(principal, {
      parentId,
      name: `${deviceName} — ${profileName} — ${stamp}.nxbackup`,
      size: input.size,
      contentType: 'application/vnd.nexus.backup',
    });
  }

  async commit(
    principal: Principal,
    uploadId: string,
    input: { deviceName: string; profileName: string },
  ) {
    const node = await this.uploads.complete(principal, uploadId);
    const [row] = await this.db
      .insert(backups)
      .values({
        id: newId(),
        ownerId: principal.userId,
        deviceName: validateName(input.deviceName),
        profileName: validateName(input.profileName),
        nodeId: node.id,
      })
      .returning();
    const all = await this.db
      .select()
      .from(backups)
      .where(
        and(
          eq(backups.ownerId, principal.userId),
          eq(backups.deviceName, (row as BackupRow).deviceName),
          eq(backups.profileName, (row as BackupRow).profileName),
        ),
      )
      .orderBy(desc(backups.createdAt), desc(backups.id));
    for (const old of all.slice(BACKUPS_KEPT))
      await this.nodes.deletePermanently(principal.userId, old.nodeId);
    return present(row as BackupRow, node.size);
  }

  async list(ownerId: string) {
    const rows = await this.db
      .select({ backup: backups, size: nodes.size })
      .from(backups)
      .innerJoin(nodes, eq(nodes.id, backups.nodeId))
      .where(eq(backups.ownerId, ownerId))
      .orderBy(desc(backups.createdAt));
    return rows.map((row) => present(row.backup, row.size));
  }

  async remove(ownerId: string, id: string): Promise<void> {
    const [row] = await this.db
      .select()
      .from(backups)
      .where(and(eq(backups.id, id), eq(backups.ownerId, ownerId)));
    if (row === undefined)
      throw new DomainError('backup_not_found', 404, 'Not Found', 'Nie znaleziono kopii zapasowej');
    await this.nodes.deletePermanently(ownerId, row.nodeId);
  }
}
