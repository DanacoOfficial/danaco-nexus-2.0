import { Controller, HttpCode, Inject, Post, Req, Res, UseGuards } from '@nestjs/common';
import { ApiExcludeController } from '@nestjs/swagger';
import type { FastifyReply, FastifyRequest } from 'fastify';
import { RateLimiter } from '../rate-limit/rate-limiter.js';
import { handleSyncCommand } from '../sync/sync.controller.js';
import { SyncService } from '../sync/sync.service.js';
import { NexusAuth, NexusTokenGuard, type NexusIdentity } from './nexus-token.guard.js';

/**
 * Protokół Chromium Sync z tokenami Danaco Nexus: `POST <sync_url>/command/`; Caddy zdejmuje prefiks
 * `/nexus-one/sync`, więc przeglądarka ustawia `nexus_sync_url = <api>/nexus-one/sync/v1/sync`.
 */
@ApiExcludeController()
@Controller('v1/sync')
@UseGuards(NexusTokenGuard)
export class NexusSyncController {
  constructor(
    private readonly sync: SyncService,
    @Inject(RateLimiter) private readonly limiter: Pick<RateLimiter, 'consume'>,
  ) {}

  @Post('command')
  @HttpCode(200)
  async command(
    @NexusAuth() identity: NexusIdentity,
    @Req() request: FastifyRequest,
    @Res() reply: FastifyReply,
  ): Promise<void> {
    await handleSyncCommand(this.sync, this.limiter, identity.userId, request, reply);
  }
}
