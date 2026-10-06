import { Controller, HttpCode, Post, Req, Res, UseGuards } from '@nestjs/common';
import { ApiBearerAuth, ApiConsumes, ApiOkResponse, ApiProduces, ApiTags } from '@nestjs/swagger';
import type { FastifyReply, FastifyRequest } from 'fastify';
import { gunzipSync } from 'node:zlib';
import { DomainError } from '../common/problem.js';
import { RATE_LIMITS, RateLimiter } from '../rate-limit/rate-limiter.js';
import { Auth, AuthGuard, RequireScope } from '../tokens/auth.guard.js';
import type { AccessTokenClaims } from '../tokens/token.service.js';
import { ProtocolError, decodeClientMessage, encodeResponse } from './protocol.js';
import { InvalidSyncRequest, SyncService } from './sync.service.js';

export const SYNC_MAX_BODY_BYTES = 10 * 1024 * 1024;

const invalidMessage = (detail: string) =>
  new DomainError('invalid_sync_message', 400, 'Bad Request', detail);

/**
 * Punkt końcowy protokołu Chromium Sync: `POST <sync_url>/command/` z treścią `ClientToServerMessage`
 * (protobuf, opcjonalnie gzip). Przeglądarka ustawia adres `https://<account>/v1/sync` (ADR-0005).
 */
@ApiTags('sync')
@ApiBearerAuth('bearer')
@Controller('v1/sync')
@UseGuards(AuthGuard)
@RequireScope('sync')
export class SyncController {
  constructor(
    private readonly sync: SyncService,
    private readonly limiter: RateLimiter,
  ) {}

  @Post('command')
  @HttpCode(200)
  @ApiConsumes('application/octet-stream')
  @ApiProduces('application/octet-stream')
  @ApiOkResponse({ description: 'ClientToServerResponse (protobuf)' })
  async command(
    @Auth() auth: AccessTokenClaims,
    @Req() request: FastifyRequest,
    @Res() reply: FastifyReply,
  ): Promise<void> {
    await handleSyncCommand(this.sync, this.limiter, auth.userId, request, reply);
  }
}

/**
 * Obsługa `ClientToServerMessage` wspólna dla trybu konta (tokeny Nexus Account) i trybu Sync Nexus One
 * (tokeny Danaco Nexus, ADR-0042): limit zapytań, gzip, dekodowanie, transakcja Sync i odpowiedź protobuf.
 */
export async function handleSyncCommand(
  sync: SyncService,
  limiter: Pick<RateLimiter, 'consume'>,
  userId: string,
  request: FastifyRequest,
  reply: FastifyReply,
): Promise<void> {
  await limiter.consume(RATE_LIMITS.sync, userId);
  if (!Buffer.isBuffer(request.body))
    throw invalidMessage('Oczekiwano treści application/octet-stream');
  let message;
  try {
    const raw =
      request.headers['content-encoding'] === 'gzip'
        ? gunzipSync(request.body, { maxOutputLength: SYNC_MAX_BODY_BYTES })
        : request.body;
    message = decodeClientMessage(raw);
  } catch (error) {
    throw invalidMessage(
      error instanceof Error ? error.message : 'Nieprawidłowa wiadomość protokołu',
    );
  }
  let response;
  try {
    response = await sync.handle(userId, message);
  } catch (error) {
    if (error instanceof InvalidSyncRequest || error instanceof ProtocolError) {
      throw invalidMessage(error.message);
    }
    throw error;
  }
  await reply
    .header('content-type', 'application/octet-stream')
    .header('cache-control', 'no-store')
    .send(Buffer.from(encodeResponse(response)));
}
