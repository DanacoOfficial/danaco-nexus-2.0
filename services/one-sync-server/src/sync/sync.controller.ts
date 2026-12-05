// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-sync-server/src/sync/sync.controller.ts
// Responsibility:   Implements sync.controller.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { Controller, HttpCode, Inject, Post, Req, Res, UseGuards } from '@nestjs/common';
import type { FastifyReply, FastifyRequest } from 'fastify';
import { gunzipSync } from 'node:zlib';
import {
  NexusAuth,
  NexusTokenGuard,
  type NexusIdentity,
} from '../token-guard/nexus-token.guard.js';
import { DomainError } from '../common/problem.js';
import { RATE_LIMITER, RATE_LIMITS, type RateLimiter } from '../common/rate-limiter.js';
import {
  ProtocolError,
  decodeClientMessage,
  encodeResponse,
  type ClientToServerMessage,
} from '../protocol/protocol.js';
import { InvalidSyncRequest } from './sync-errors.js';
import { SyncService } from './sync.service.js';

export const SYNC_MAX_BODY_BYTES = 10 * 1024 * 1024;

const invalidMessage = (detail: string) =>
  new DomainError('invalid_sync_message', 400, 'Bad Request', detail);

function decodeBody(request: FastifyRequest): ClientToServerMessage {
  if (!Buffer.isBuffer(request.body)) {
    throw invalidMessage('Oczekiwano treści application/octet-stream');
  }
  try {
    const raw =
      request.headers['content-encoding'] === 'gzip'
        ? gunzipSync(request.body, { maxOutputLength: SYNC_MAX_BODY_BYTES })
        : request.body;
    return decodeClientMessage(raw);
  } catch (error) {
    throw invalidMessage(
      error instanceof Error ? error.message : 'Nieprawidłowa wiadomość protokołu',
    );
  }
}

/**
 * Kontroler obsługuje protokół Chromium Sync na tokenach Nexus Home: `POST <sync_url>/command/` z treścią `ClientToServerMessage`
 * (protobuf, opcjonalnie gzip). Caddy zdejmuje prefiks `/nexus-one/sync`, więc przeglądarka ustawia
 * `nexus_sync_url = <api>/nexus-one/sync/v1/sync`.
 */
@Controller('v1/sync')
@UseGuards(NexusTokenGuard)
export class SyncController {
  constructor(
    private readonly sync: SyncService,
    @Inject(RATE_LIMITER) private readonly limiter: RateLimiter,
  ) {}

  @Post('command')
  @HttpCode(200)
  async command(
    @NexusAuth() identity: NexusIdentity,
    @Req() request: FastifyRequest,
    @Res() reply: FastifyReply,
  ): Promise<void> {
    await this.limiter.consume(RATE_LIMITS.sync, identity.userId);
    const message = decodeBody(request);
    let response;
    try {
      response = await this.sync.handle(identity.userId, message);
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
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
