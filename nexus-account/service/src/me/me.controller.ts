import {
  Body,
  Controller,
  Delete,
  Get,
  HttpCode,
  Param,
  Patch,
  Post,
  Put,
  Query,
  Req,
  Res,
  UseGuards,
} from '@nestjs/common';
import {
  ApiBearerAuth,
  ApiConsumes,
  ApiCreatedResponse,
  ApiNoContentResponse,
  ApiOkResponse,
  ApiProduces,
  ApiTags,
} from '@nestjs/swagger';
import type { FastifyReply, FastifyRequest } from 'fastify';
import type { z } from 'zod';
import { AvatarService } from './avatar.service.js';
import { Auth, AuthGuard, RequestInfo, RequireScope } from '../tokens/auth.guard.js';
import type { AccessTokenClaims } from '../tokens/token.service.js';
import type { RequestContext } from '../audit/audit.service.js';
import { DomainError } from '../common/problem.js';
import { AuditService } from '../audit/audit.service.js';
import { AccountService } from '../auth/account.service.js';
import { TotpService } from '../auth/totp.service.js';
import { changePasswordRequest } from '../auth/schemas.js';
import { SessionService } from '../sessions/session.service.js';
import { ProfileService } from './profile.service.js';
import {
  codeRequest,
  devicesResponse,
  idParam,
  passwordConfirmRequest,
  profileResponse,
  recoveryCodesResponse,
  renameDeviceRequest,
  revokedResponse,
  securityEventsQuery,
  securityEventsResponse,
  sessionsResponse,
  totpEnrollResponse,
  updateProfileRequest,
} from './schemas.js';

@ApiTags('me')
@ApiBearerAuth('bearer')
@Controller('v1/me')
@UseGuards(AuthGuard)
@RequireScope('account')
export class MeController {
  constructor(
    private readonly profiles: ProfileService,
    private readonly accounts: AccountService,
    private readonly totp: TotpService,
    private readonly sessions: SessionService,
    private readonly audit: AuditService,
    private readonly avatars: AvatarService,
  ) {}

  @Get()
  @ApiOkResponse({ standardSchema: profileResponse })
  profile(@Auth() auth: AccessTokenClaims): Promise<z.infer<typeof profileResponse>> {
    return this.profiles.get(auth.userId);
  }

  @Patch()
  @ApiOkResponse({ standardSchema: profileResponse })
  update(
    @Auth() auth: AccessTokenClaims,
    @Body({ schema: updateProfileRequest }) body: z.infer<typeof updateProfileRequest>,
  ) {
    return this.profiles.update(auth.userId, body);
  }

  /** Obraz jako surowa treść żądania (`image/*`), maks. 5 MiB; zapis w Nexus Cloud. */
  @Put('avatar')
  @HttpCode(204)
  @ApiConsumes('image/jpeg', 'image/png', 'image/webp', 'image/avif', 'image/gif', 'image/heif')
  @ApiNoContentResponse()
  async uploadAvatar(
    @Auth() auth: AccessTokenClaims,
    @Req() request: FastifyRequest,
  ): Promise<void> {
    const body = Buffer.isBuffer(request.body) ? request.body : Buffer.alloc(0);
    await this.avatars.upload(auth.userId, body);
  }

  @Get('avatar')
  @ApiProduces('image/webp')
  @ApiOkResponse({ description: 'Awatar 512×512 WebP' })
  async avatar(@Auth() auth: AccessTokenClaims, @Res() reply: FastifyReply): Promise<void> {
    const image = await this.avatars.download(auth.userId);
    await reply
      .header('content-type', 'image/webp')
      .header('cache-control', 'private, max-age=300')
      .send(image);
  }

  @Delete('avatar')
  @HttpCode(204)
  @ApiNoContentResponse()
  async removeAvatar(@Auth() auth: AccessTokenClaims): Promise<void> {
    await this.avatars.remove(auth.userId);
  }

  @Put('password')
  @HttpCode(204)
  @ApiNoContentResponse()
  async changePassword(
    @Auth() auth: AccessTokenClaims,
    @Body({ schema: changePasswordRequest }) body: z.infer<typeof changePasswordRequest>,
    @RequestInfo() context: RequestContext,
  ): Promise<void> {
    await this.accounts.changePassword(
      auth.userId,
      auth.sessionId,
      body.currentPassword,
      body.newPassword,
      context,
    );
  }

  @Post('totp')
  @ApiCreatedResponse({ standardSchema: totpEnrollResponse })
  enrollTotp(@Auth() auth: AccessTokenClaims): Promise<z.infer<typeof totpEnrollResponse>> {
    return this.totp.enroll(auth.userId);
  }

  @Post('totp/confirm')
  @HttpCode(200)
  @ApiOkResponse({ standardSchema: recoveryCodesResponse })
  async confirmTotp(
    @Auth() auth: AccessTokenClaims,
    @Body({ schema: codeRequest }) body: z.infer<typeof codeRequest>,
    @RequestInfo() context: RequestContext,
  ): Promise<z.infer<typeof recoveryCodesResponse>> {
    const recoveryCodes = await this.totp.confirm(auth.userId, body.code);
    await this.audit.record('mfa.totp_enabled', auth.userId, context);
    return { recoveryCodes };
  }

  /** Wyłączenie TOTP wymaga hasła i kończy pozostałe sesje — przejęta sesja nie obniży ochrony konta niezauważenie. */
  @Delete('totp')
  @HttpCode(204)
  @ApiNoContentResponse()
  async disableTotp(
    @Auth() auth: AccessTokenClaims,
    @Body({ schema: passwordConfirmRequest }) body: z.infer<typeof passwordConfirmRequest>,
    @RequestInfo() context: RequestContext,
  ): Promise<void> {
    await this.accounts.assertPassword(auth.userId, body.password);
    await this.totp.disable(auth.userId);
    await this.sessions.revokeAll(auth.userId, auth.sessionId, context);
    await this.audit.record('mfa.totp_disabled', auth.userId, context);
  }

  @Post('recovery-codes')
  @HttpCode(200)
  @ApiOkResponse({ standardSchema: recoveryCodesResponse })
  async regenerateRecoveryCodes(
    @Auth() auth: AccessTokenClaims,
    @Body({ schema: passwordConfirmRequest }) body: z.infer<typeof passwordConfirmRequest>,
    @RequestInfo() context: RequestContext,
  ): Promise<z.infer<typeof recoveryCodesResponse>> {
    await this.accounts.assertPassword(auth.userId, body.password);
    if (!(await this.totp.isEnabled(auth.userId))) {
      throw new DomainError(
        'totp_not_enabled',
        409,
        'Conflict',
        'Kody zapasowe wymagają włączonego TOTP',
      );
    }
    const recoveryCodes = await this.totp.regenerateRecoveryCodes(auth.userId);
    await this.audit.record('mfa.recovery_codes_generated', auth.userId, context);
    return { recoveryCodes };
  }

  @Get('sessions')
  @ApiOkResponse({ standardSchema: sessionsResponse })
  async listSessions(@Auth() auth: AccessTokenClaims): Promise<z.infer<typeof sessionsResponse>> {
    return { items: await this.sessions.list(auth.userId, auth.sessionId) };
  }

  @Delete('sessions/:id')
  @HttpCode(204)
  @ApiNoContentResponse()
  async revokeSession(
    @Auth() auth: AccessTokenClaims,
    @Param('id', { schema: idParam }) id: string,
    @RequestInfo() context: RequestContext,
  ): Promise<void> {
    await this.sessions.revoke(auth.userId, id, context);
  }

  @Post('sessions/revoke-others')
  @HttpCode(200)
  @ApiOkResponse({ standardSchema: revokedResponse })
  async revokeOthers(
    @Auth() auth: AccessTokenClaims,
    @RequestInfo() context: RequestContext,
  ): Promise<z.infer<typeof revokedResponse>> {
    return { revoked: await this.sessions.revokeAll(auth.userId, auth.sessionId, context) };
  }

  @Get('devices')
  @ApiOkResponse({ standardSchema: devicesResponse })
  async listDevices(@Auth() auth: AccessTokenClaims): Promise<z.infer<typeof devicesResponse>> {
    return { items: await this.sessions.listDevices(auth.userId) };
  }

  @Patch('devices/:id')
  @HttpCode(204)
  @ApiNoContentResponse()
  async renameDevice(
    @Auth() auth: AccessTokenClaims,
    @Param('id', { schema: idParam }) id: string,
    @Body({ schema: renameDeviceRequest }) body: z.infer<typeof renameDeviceRequest>,
  ): Promise<void> {
    await this.sessions.renameDevice(auth.userId, id, body.name);
  }

  @Delete('devices/:id')
  @HttpCode(204)
  @ApiNoContentResponse()
  async removeDevice(
    @Auth() auth: AccessTokenClaims,
    @Param('id', { schema: idParam }) id: string,
    @RequestInfo() context: RequestContext,
  ): Promise<void> {
    await this.sessions.removeDevice(auth.userId, id, context);
  }

  @Get('security-events')
  @ApiOkResponse({ standardSchema: securityEventsResponse })
  async securityEvents(
    @Auth() auth: AccessTokenClaims,
    @Query({ schema: securityEventsQuery }) query: z.infer<typeof securityEventsQuery>,
  ): Promise<z.infer<typeof securityEventsResponse>> {
    const rows = await this.audit.listForUser(
      auth.userId,
      query.limit,
      query.before === undefined ? undefined : new Date(query.before),
    );
    const items = rows.map((row) => ({ ...row, createdAt: row.createdAt.toISOString() }));
    return {
      items,
      nextBefore: items.length === query.limit ? (items.at(-1)?.createdAt ?? null) : null,
    };
  }
}
