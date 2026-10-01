import { Inject, Injectable } from '@nestjs/common';
import { and, desc, eq, isNull, sql } from 'drizzle-orm';
import { hash, verify } from 'argon2';
import { createHash, randomBytes } from 'node:crypto';
import { DATABASE, type Database } from '../database/database.module.js';
import { nodes, shares } from '../database/schema.js';
import { newId } from '../common/ids.js';
import { DomainError } from '../common/problem.js';
import { NodesService, presentNode, type NodeRow } from '../files/nodes.service.js';
import { VersionsService } from '../files/versions.service.js';

type ShareRow = typeof shares.$inferSelect;

export interface CreateShareInput {
  nodeId: string;
  permission: 'view' | 'download';
  password?: string | undefined;
  expiresAt?: string | undefined;
}

const shareNotFound = () =>
  new DomainError('share_not_found', 404, 'Not Found', 'Link wygasł albo nie istnieje');
const passwordRequired = () =>
  new DomainError('share_password_required', 401, 'Unauthorized', 'Link jest chroniony hasłem');

/** Po tylu kolejnych błędnych hasłach link jest blokowany; każda następna porażka podwaja blokadę. */
export const SHARE_PASSWORD_MAX_ATTEMPTS = 5;
const SHARE_LOCK_BASE_MS = 60_000;
const SHARE_LOCK_MAX_MS = 24 * 60 * 60_000;

/** Czas blokady po `attempts` kolejnych porażkach (0 poniżej progu). */
export function shareLockDuration(attempts: number): number {
  if (attempts < SHARE_PASSWORD_MAX_ATTEMPTS) return 0;
  return Math.min(
    SHARE_LOCK_BASE_MS * 2 ** (attempts - SHARE_PASSWORD_MAX_ATTEMPTS),
    SHARE_LOCK_MAX_MS,
  );
}

/** Token linku trafia do bazy wyłącznie jako skrót SHA-256 — wyciek bazy nie ujawnia linków. */
const tokenHash = (token: string) => createHash('sha256').update(token).digest('hex');

function presentShare(row: ShareRow) {
  return {
    id: row.id,
    nodeId: row.nodeId,
    permission: row.permission,
    passwordProtected: row.passwordHash !== null,
    expiresAt: row.expiresAt?.toISOString() ?? null,
    downloadCount: row.downloadCount,
    createdAt: row.createdAt.toISOString(),
  };
}

@Injectable()
export class SharesService {
  constructor(
    @Inject(DATABASE) private readonly db: Database,
    private readonly nodes: NodesService,
    private readonly versions: VersionsService,
  ) {}

  async create(ownerId: string, input: CreateShareInput) {
    await this.nodes.get(ownerId, input.nodeId);
    const expiresAt = input.expiresAt === undefined ? null : new Date(input.expiresAt);
    if (expiresAt !== null && expiresAt.getTime() <= Date.now()) {
      throw new DomainError(
        'invalid_expiry',
        400,
        'Bad Request',
        'Data wygaśnięcia musi być w przyszłości',
      );
    }
    const token = randomBytes(24).toString('base64url');
    const [row] = await this.db
      .insert(shares)
      .values({
        id: newId(),
        nodeId: input.nodeId,
        ownerId,
        tokenHash: tokenHash(token),
        permission: input.permission,
        passwordHash: input.password === undefined ? null : await hash(input.password),
        expiresAt,
      })
      .returning();
    // Token jest zwracany tylko raz, przy utworzeniu.
    return { ...presentShare(row as ShareRow), token };
  }

  async list(ownerId: string, nodeId: string) {
    await this.nodes.get(ownerId, nodeId);
    const rows = await this.db
      .select()
      .from(shares)
      .where(and(eq(shares.nodeId, nodeId), eq(shares.ownerId, ownerId), isNull(shares.revokedAt)))
      .orderBy(desc(shares.createdAt));
    return rows.map(presentShare);
  }

  async revoke(ownerId: string, id: string): Promise<void> {
    const revoked = await this.db
      .update(shares)
      .set({ revokedAt: new Date() })
      .where(and(eq(shares.id, id), eq(shares.ownerId, ownerId), isNull(shares.revokedAt)))
      .returning({ id: shares.id });
    if (revoked.length === 0) throw shareNotFound();
  }

  /** Dostęp przez link: aktywny, niewygasły, element poza koszem, poprawne hasło (jeśli ustawione). */
  private async resolve(
    token: string,
    password: string | undefined,
  ): Promise<{ share: ShareRow; node: NodeRow }> {
    const [found] = await this.db
      .select({ share: shares, node: nodes })
      .from(shares)
      .innerJoin(nodes, eq(nodes.id, shares.nodeId))
      .where(eq(shares.tokenHash, tokenHash(token)));
    if (
      found === undefined ||
      found.share.revokedAt !== null ||
      (found.share.expiresAt !== null && found.share.expiresAt.getTime() <= Date.now()) ||
      found.node.trashedAt !== null
    ) {
      throw shareNotFound();
    }
    if (found.share.passwordHash !== null) {
      if (password === undefined) throw passwordRequired();
      const lockedUntil = found.share.passwordLockedUntil;
      // Blokada sprawdzana przed Argon2: zablokowany link nie kosztuje serwera obliczeń.
      if (lockedUntil !== null && lockedUntil.getTime() > Date.now()) {
        throw new DomainError(
          'share_password_locked',
          429,
          'Too Many Requests',
          'Zbyt wiele nieudanych prób hasła — spróbuj później',
          { retryAfter: Math.ceil((lockedUntil.getTime() - Date.now()) / 1000) },
        );
      }
      if (!(await verify(found.share.passwordHash, password))) {
        await this.recordFailure(found.share.id);
        throw new DomainError(
          'share_password_invalid',
          403,
          'Forbidden',
          'Nieprawidłowe hasło linku',
        );
      }
      if (found.share.failedPasswordAttempts > 0) {
        await this.db
          .update(shares)
          .set({ failedPasswordAttempts: 0, passwordLockedUntil: null })
          .where(eq(shares.id, found.share.id));
      }
    }
    return found;
  }

  /** Licznik zwiększany atomowo w bazie — działa przy wielu replikach bez współdzielonej pamięci. */
  private async recordFailure(id: string): Promise<void> {
    const [row] = await this.db
      .update(shares)
      .set({ failedPasswordAttempts: sql`${shares.failedPasswordAttempts} + 1` })
      .where(eq(shares.id, id))
      .returning({ attempts: shares.failedPasswordAttempts });
    const lock = shareLockDuration(row?.attempts ?? 0);
    if (lock > 0) {
      await this.db
        .update(shares)
        .set({ passwordLockedUntil: new Date(Date.now() + lock) })
        .where(eq(shares.id, id));
    }
  }

  async describe(token: string, password: string | undefined) {
    const { share, node } = await this.resolve(token, password);
    const children = node.kind === 'folder' ? await this.nodes.list(node.ownerId, node.id) : [];
    return { permission: share.permission, node: presentNode(node), children };
  }

  /** Pobranie przez link: sam plik albo plik wewnątrz udostępnionego folderu (`itemId`). */
  async download(
    token: string,
    password: string | undefined,
    itemId: string | undefined,
    range: string | undefined,
  ) {
    const { share, node } = await this.resolve(token, password);
    if (share.permission !== 'download') {
      throw new DomainError(
        'share_view_only',
        403,
        'Forbidden',
        'Link pozwala tylko na podgląd listy',
      );
    }
    let target = node;
    if (itemId !== undefined && itemId !== node.id) {
      const item = await this.nodes.get(node.ownerId, itemId);
      if (item.parentId !== node.id) throw shareNotFound();
      target = item;
    }
    const download = await this.versions.openNode(target, undefined, range);
    await this.db
      .update(shares)
      .set({ downloadCount: sql`${shares.downloadCount} + 1` })
      .where(eq(shares.id, share.id));
    return download;
  }
}
