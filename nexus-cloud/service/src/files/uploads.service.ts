import { Inject, Injectable } from '@nestjs/common';
import { and, asc, eq, isNull, lt, sql } from 'drizzle-orm';
import { createHash } from 'node:crypto';
import { PassThrough } from 'node:stream';
import { APP_CONFIG, type AppConfig } from '../config/config.js';
import { DATABASE, type Database } from '../database/database.module.js';
import { fileVersions, nodes, storageUsage, uploadParts, uploads } from '../database/schema.js';
import { newId } from '../common/ids.js';
import { DomainError } from '../common/problem.js';
import { ObjectStorage } from '../storage/object-storage.js';
import { ClamAvScanner, type ScanResult } from '../scanning/clamav.js';
import { PlansService } from '../plans/plans.service.js';
import type { Principal } from '../auth/auth.guard.js';
import {
  NodesService,
  isUniqueViolation,
  presentNode,
  validateName,
  type NodeRow,
} from './nodes.service.js';

export interface CreateUploadInput {
  parentId: string | null;
  name: string;
  size: number;
  contentType: string;
  targetNodeId?: string | undefined;
}

const uploadNotFound = () =>
  new DomainError('upload_not_found', 404, 'Not Found', 'Nie znaleziono uploadu albo wygasł');
const quotaExceeded = (limit: number) =>
  new DomainError('quota_exceeded', 413, 'Payload Too Large', 'Brak miejsca w planie Nexus Cloud', {
    limit,
  });

type UploadRow = typeof uploads.$inferSelect;

/**
 * Upload wieloczęściowy i wznawialny: klient wysyła części o stałym rozmiarze w dowolnej kolejności,
 * po przerwaniu sprawdza, których brakuje (`GET /v1/uploads/:id`), a zakończenie składa obiekt S3,
 * liczy SHA-256 i skanuje treść w ClamAV jednym przebiegiem strumienia.
 */
@Injectable()
export class UploadsService {
  constructor(
    @Inject(DATABASE) private readonly db: Database,
    @Inject(APP_CONFIG) private readonly config: AppConfig,
    private readonly storage: ObjectStorage,
    private readonly scanner: ClamAvScanner,
    private readonly plans: PlansService,
    private readonly nodes: NodesService,
  ) {}

  private partCount(upload: Pick<UploadRow, 'size' | 'partSize'>): number {
    return Math.max(1, Math.ceil(upload.size / upload.partSize));
  }

  private expectedPartSize(upload: UploadRow, partNumber: number): number {
    const count = this.partCount(upload);
    return partNumber < count ? upload.partSize : upload.size - upload.partSize * (count - 1);
  }

  async create(principal: Principal, input: CreateUploadInput) {
    const limits = await this.plans.limits(principal.plan);
    if (input.size > limits.cloudMaxFileBytes) {
      throw new DomainError(
        'file_too_large',
        413,
        'Payload Too Large',
        'Plik przekracza limit planu',
        {
          limit: limits.cloudMaxFileBytes,
        },
      );
    }
    if ((await this.nodes.usage(principal.userId)) + input.size > limits.cloudStorageBytes) {
      throw quotaExceeded(limits.cloudStorageBytes);
    }
    const name = validateName(input.name);
    let parentId = input.parentId;
    if (input.targetNodeId !== undefined) {
      const target = await this.nodes.get(principal.userId, input.targetNodeId);
      if (target.kind !== 'file')
        throw new DomainError('not_a_file', 409, 'Conflict', 'Nowa wersja wymaga pliku');
      parentId = target.parentId;
    } else {
      await this.nodes.assertFolder(principal.userId, parentId);
    }
    const id = newId();
    const objectKey = `files/${principal.userId}/${id}`;
    const s3UploadId = await this.storage.createMultipart(objectKey, input.contentType);
    const [row] = await this.db
      .insert(uploads)
      .values({
        id,
        ownerId: principal.userId,
        parentId,
        targetNodeId: input.targetNodeId ?? null,
        name,
        size: input.size,
        contentType: input.contentType,
        partSize: this.config.UPLOAD_PART_SIZE,
        objectKey,
        s3UploadId,
        expiresAt: new Date(Date.now() + this.config.UPLOAD_TTL_HOURS * 3600 * 1000),
      })
      .returning();
    return this.present(row as UploadRow, []);
  }

  private present(upload: UploadRow, received: readonly number[]) {
    return {
      id: upload.id,
      name: upload.name,
      size: upload.size,
      partSize: upload.partSize,
      partCount: this.partCount(upload),
      receivedParts: [...received].sort((left, right) => left - right),
      status: upload.status,
      expiresAt: upload.expiresAt.toISOString(),
    };
  }

  private async openUpload(ownerId: string, id: string): Promise<UploadRow> {
    const [upload] = await this.db
      .select()
      .from(uploads)
      .where(and(eq(uploads.id, id), eq(uploads.ownerId, ownerId)));
    if (
      upload === undefined ||
      upload.status !== 'open' ||
      upload.expiresAt.getTime() < Date.now()
    ) {
      throw uploadNotFound();
    }
    return upload;
  }

  async status(ownerId: string, id: string) {
    const upload = await this.openUpload(ownerId, id);
    const parts = await this.db
      .select({ partNumber: uploadParts.partNumber })
      .from(uploadParts)
      .where(eq(uploadParts.uploadId, id));
    return this.present(
      upload,
      parts.map((part) => part.partNumber),
    );
  }

  async putPart(ownerId: string, id: string, partNumber: number, body: Buffer) {
    const upload = await this.openUpload(ownerId, id);
    if (!Number.isInteger(partNumber) || partNumber < 1 || partNumber > this.partCount(upload)) {
      throw new DomainError(
        'invalid_part',
        400,
        'Bad Request',
        'Numer części spoza zakresu uploadu',
      );
    }
    const expected = this.expectedPartSize(upload, partNumber);
    if (body.length !== expected) {
      throw new DomainError(
        'invalid_part',
        400,
        'Bad Request',
        `Część ${partNumber} musi mieć ${expected} bajtów`,
        {
          expected,
        },
      );
    }
    const etag = await this.storage.uploadPart(
      upload.objectKey,
      upload.s3UploadId,
      partNumber,
      body,
    );
    const sha256 = createHash('sha256').update(body).digest('hex');
    await this.db
      .insert(uploadParts)
      .values({ uploadId: id, partNumber, etag, size: body.length, sha256 })
      .onConflictDoUpdate({
        target: [uploadParts.uploadId, uploadParts.partNumber],
        set: { etag, size: body.length, sha256 },
      });
    return { partNumber, sha256 };
  }

  /** Jeden przebieg strumienia obiektu: SHA-256 całości i skan antywirusowy. */
  private async hashAndScan(
    objectKey: string,
  ): Promise<{ sha256: string; scan: ScanResult | undefined }> {
    const { body } = await this.storage.get(objectKey);
    const hash = createHash('sha256');
    const forScanner = new PassThrough();
    body.on('data', (chunk: Buffer) => hash.update(chunk));
    body.pipe(forScanner);
    let scan: ScanResult | undefined;
    try {
      scan = await this.scanner.scan(forScanner);
    } catch {
      // Skaner nie czyta już strumienia — odpięcie, inaczej zapełniony bufor wstrzyma odczyt z magazynu.
      scan = undefined;
      body.unpipe(forScanner);
      forScanner.destroy();
      body.resume();
    }
    await new Promise<void>((resolve, reject) => {
      if (body.readableEnded) resolve();
      else body.on('end', () => resolve()).on('error', reject);
    });
    return { sha256: hash.digest('hex'), scan };
  }

  async complete(principal: Principal, id: string) {
    const upload = await this.openUpload(principal.userId, id);
    const parts = await this.db
      .select()
      .from(uploadParts)
      .where(eq(uploadParts.uploadId, id))
      .orderBy(asc(uploadParts.partNumber));
    const missing = Array.from({ length: this.partCount(upload) }, (_, index) => index + 1).filter(
      (number) => !parts.some((part) => part.partNumber === number),
    );
    if (missing.length > 0) {
      throw new DomainError('upload_incomplete', 409, 'Conflict', 'Brakuje części uploadu', {
        missing,
      });
    }
    await this.db.update(uploads).set({ status: 'completing' }).where(eq(uploads.id, id));
    let assembled = false;
    let sha256: string;
    let scan: ScanResult | undefined;
    try {
      await this.storage.completeMultipart(upload.objectKey, upload.s3UploadId, parts);
      assembled = true;
      ({ sha256, scan } = await this.hashAndScan(upload.objectKey));
    } catch (error) {
      // Błąd magazynu przy składaniu albo odczycie: upload nie może zostać w stanie „completing”.
      // Sprzątanie najlepszym wysiłkiem — pierwotny błąd jest ważniejszy niż błąd sprzątania.
      await (
        assembled
          ? this.storage.delete(upload.objectKey)
          : this.storage.abortMultipart(upload.objectKey, upload.s3UploadId)
      ).catch(() => undefined);
      await this.db.update(uploads).set({ status: 'aborted' }).where(eq(uploads.id, id));
      throw error;
    }
    if (scan?.status !== 'clean') {
      // Treść zainfekowana albo brak werdyktu skanera (fail-closed): obiekt nie zostaje w magazynie.
      await this.storage.delete(upload.objectKey);
      await this.db.update(uploads).set({ status: 'aborted' }).where(eq(uploads.id, id));
      if (scan === undefined) {
        throw new DomainError(
          'scan_unavailable',
          503,
          'Service Unavailable',
          'Skaner antywirusowy jest chwilowo niedostępny',
        );
      }
      throw new DomainError(
        'file_infected',
        422,
        'Unprocessable Content',
        'Plik zawiera złośliwe oprogramowanie',
        {
          signature: scan.signature,
        },
      );
    }
    const limits = await this.plans.limits(principal.plan);

    try {
      const node = await this.db.transaction(async (tx) => {
        const versionId = newId();
        const nodeId = upload.targetNodeId ?? newId();
        if (upload.targetNodeId === null) {
          await tx.insert(nodes).values({
            id: nodeId,
            ownerId: principal.userId,
            parentId: upload.parentId,
            name: upload.name,
            kind: 'file',
            contentType: upload.contentType,
          });
        }
        // Dotychczasowa wersja bieżąca przechodzi do historii na okres wynikający z planu.
        await tx
          .update(fileVersions)
          .set({
            expiresAt: new Date(Date.now() + limits.fileVersionsRetentionDays * 24 * 3600 * 1000),
          })
          .where(and(eq(fileVersions.nodeId, nodeId), isNull(fileVersions.expiresAt)));
        await tx.insert(fileVersions).values({
          id: versionId,
          nodeId,
          objectKey: upload.objectKey,
          size: upload.size,
          sha256,
          contentType: upload.contentType,
          scanStatus: 'clean',
        });
        const [row] = await tx
          .update(nodes)
          .set({
            currentVersionId: versionId,
            size: upload.size,
            contentType: upload.contentType,
            updatedAt: new Date(),
          })
          .where(eq(nodes.id, nodeId))
          .returning();
        await tx
          .insert(storageUsage)
          .values({ ownerId: principal.userId, bytes: upload.size })
          .onConflictDoUpdate({
            target: storageUsage.ownerId,
            set: { bytes: sql`${storageUsage.bytes} + ${upload.size}` },
          });
        await tx.update(uploads).set({ status: 'completed' }).where(eq(uploads.id, id));
        return row as NodeRow;
      });
      return { ...presentNode(node), sha256 };
    } catch (error) {
      await this.storage.delete(upload.objectKey);
      await this.db.update(uploads).set({ status: 'aborted' }).where(eq(uploads.id, id));
      if (isUniqueViolation(error)) {
        throw new DomainError(
          'name_taken',
          409,
          'Conflict',
          'Element o tej nazwie już istnieje w folderze',
        );
      }
      throw error;
    }
  }

  async abort(ownerId: string, id: string): Promise<void> {
    const upload = await this.openUpload(ownerId, id);
    await this.storage.abortMultipart(upload.objectKey, upload.s3UploadId);
    await this.db.update(uploads).set({ status: 'aborted' }).where(eq(uploads.id, id));
  }

  /** Zadanie cykliczne: przerwanie przeterminowanych uploadów (zwalnia części w magazynie). */
  async abortExpired(now = new Date()): Promise<number> {
    const expired = await this.db
      .select()
      .from(uploads)
      .where(and(eq(uploads.status, 'open'), lt(uploads.expiresAt, now)));
    for (const upload of expired) {
      await this.storage.abortMultipart(upload.objectKey, upload.s3UploadId);
      await this.db.update(uploads).set({ status: 'aborted' }).where(eq(uploads.id, upload.id));
    }
    return expired.length;
  }
}
