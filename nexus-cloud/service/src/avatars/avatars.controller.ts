import {
  Body,
  Controller,
  Delete,
  Get,
  HttpCode,
  Param,
  Put,
  Res,
  UseGuards,
} from '@nestjs/common';
import { ApiBearerAuth, ApiExcludeController } from '@nestjs/swagger';
import type { FastifyReply } from 'fastify';
import { AuthGuard, CurrentPrincipal, InternalOnly, type Principal } from '../auth/auth.guard.js';
import { DomainError } from '../common/problem.js';
import { idParam } from '../files/schemas.js';
import { AvatarsService } from './avatars.service.js';

/**
 * API wewnętrzne dla Nexus Account (token usługowy `aud = nexus-internal`, zakres `cloud:avatar`).
 * Token jest wystawiany dla konkretnego konta — `sub` musi zgadzać się z kontem w ścieżce.
 */
@ApiExcludeController()
@ApiBearerAuth('bearer')
@Controller('internal/v1/avatars')
@UseGuards(AuthGuard)
@InternalOnly('cloud:avatar')
export class AvatarsController {
  constructor(private readonly avatars: AvatarsService) {}

  private assertSubject(principal: Principal, userId: string): void {
    if (principal.userId !== userId) {
      throw new DomainError(
        'insufficient_scope',
        403,
        'Forbidden',
        'Token wystawiono dla innego konta',
      );
    }
  }

  @Put(':userId')
  put(
    @CurrentPrincipal() principal: Principal,
    @Param('userId', { schema: idParam }) userId: string,
    @Body() body: unknown,
  ) {
    this.assertSubject(principal, userId);
    return this.avatars.put(userId, Buffer.isBuffer(body) ? body : Buffer.alloc(0));
  }

  @Get(':userId')
  async get(
    @CurrentPrincipal() principal: Principal,
    @Param('userId', { schema: idParam }) userId: string,
    @Res() reply: FastifyReply,
  ): Promise<void> {
    this.assertSubject(principal, userId);
    const object = await this.avatars.get(userId);
    await reply
      .header('content-type', 'image/webp')
      .header('cache-control', 'no-store')
      .send(object.body);
  }

  @Delete(':userId')
  @HttpCode(204)
  async remove(
    @CurrentPrincipal() principal: Principal,
    @Param('userId', { schema: idParam }) userId: string,
  ) {
    this.assertSubject(principal, userId);
    await this.avatars.remove(userId);
  }
}
