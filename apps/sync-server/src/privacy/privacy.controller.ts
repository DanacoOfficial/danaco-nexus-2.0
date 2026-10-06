import {
  Body,
  Controller,
  Delete,
  Get,
  HttpCode,
  Param,
  Post,
  Res,
  UseGuards,
} from '@nestjs/common';
import {
  ApiAcceptedResponse,
  ApiBearerAuth,
  ApiNoContentResponse,
  ApiOkResponse,
  ApiProduces,
  ApiTags,
} from '@nestjs/swagger';
import type { FastifyReply } from 'fastify';
import { z } from 'zod';
import type { RequestContext } from '../audit/audit.service.js';
import { Auth, AuthGuard, RequestInfo, RequireScope } from '../tokens/auth.guard.js';
import type { AccessTokenClaims } from '../tokens/token.service.js';
import { AccountService } from '../auth/account.service.js';
import { ProfileService } from '../me/profile.service.js';
import { idParam } from '../me/schemas.js';
import { PrivacyService } from './privacy.service.js';

const exportItem = z.object({
  id: z.uuid(),
  status: z.enum(['pending', 'ready', 'failed']),
  expiresAt: z.iso.datetime(),
});
const exportsResponse = z.object({
  items: z.array(exportItem.extend({ createdAt: z.iso.datetime() })),
});
const deleteAccountRequest = z.object({ password: z.string().min(1).max(128).optional() });
const deletionResponse = z.object({ deletionScheduledAt: z.iso.datetime() });

@ApiTags('privacy')
@ApiBearerAuth('bearer')
@Controller('v1/me')
@UseGuards(AuthGuard)
@RequireScope('account')
export class PrivacyController {
  constructor(
    private readonly privacy: PrivacyService,
    private readonly accounts: AccountService,
    private readonly profiles: ProfileService,
  ) {}

  @Post('exports')
  @HttpCode(202)
  @ApiAcceptedResponse({ standardSchema: exportItem })
  requestExport(
    @Auth() auth: AccessTokenClaims,
    @RequestInfo() context: RequestContext,
  ): Promise<z.infer<typeof exportItem>> {
    return this.privacy.requestExport(auth.userId, context);
  }

  @Get('exports')
  @ApiOkResponse({ standardSchema: exportsResponse })
  async listExports(@Auth() auth: AccessTokenClaims): Promise<z.infer<typeof exportsResponse>> {
    return { items: await this.privacy.listExports(auth.userId) };
  }

  @Get('exports/:id')
  @ApiProduces('application/gzip')
  @ApiOkResponse({ description: 'Archiwum JSON (gzip)' })
  async download(
    @Auth() auth: AccessTokenClaims,
    @Param('id', { schema: idParam }) id: string,
    @Res() reply: FastifyReply,
  ): Promise<void> {
    const archive = await this.privacy.download(auth.userId, id);
    await reply
      .header('content-type', 'application/gzip')
      .header('content-disposition', `attachment; filename="nexus-account-${id}.json.gz"`)
      .header('cache-control', 'no-store')
      .send(archive);
  }

  /** Konto z hasłem potwierdza usunięcie hasłem; konto bez hasła — świeżą sesją (do 10 minut). */
  @Delete()
  @HttpCode(202)
  @ApiAcceptedResponse({ standardSchema: deletionResponse })
  async deleteAccount(
    @Auth() auth: AccessTokenClaims,
    @Body({ schema: deleteAccountRequest }) body: z.infer<typeof deleteAccountRequest>,
    @RequestInfo() context: RequestContext,
  ): Promise<z.infer<typeof deletionResponse>> {
    const profile = await this.profiles.get(auth.userId);
    if (profile.hasPassword) {
      await this.accounts.assertPassword(auth.userId, body.password ?? '');
    } else {
      await this.privacy.assertRecentSession(auth.userId, auth.sessionId);
    }
    return { deletionScheduledAt: await this.privacy.scheduleDeletion(auth.userId, context) };
  }

  @Post('deletion/cancel')
  @HttpCode(204)
  @ApiNoContentResponse()
  async cancelDeletion(
    @Auth() auth: AccessTokenClaims,
    @RequestInfo() context: RequestContext,
  ): Promise<void> {
    await this.privacy.cancelDeletion(auth.userId, context);
  }
}
