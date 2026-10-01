import {
  Body,
  Controller,
  Delete,
  Get,
  Headers,
  HttpCode,
  Param,
  Post,
  Query,
  Res,
  UseGuards,
} from '@nestjs/common';
import {
  ApiBearerAuth,
  ApiCreatedResponse,
  ApiNoContentResponse,
  ApiOkResponse,
  ApiPartialContentResponse,
  ApiTags,
} from '@nestjs/swagger';
import type { FastifyReply } from 'fastify';
import { z } from 'zod';
import { AuthGuard, CurrentPrincipal, Public, type Principal } from '../auth/auth.guard.js';
import { idParam, nodeSchema, sendDownload } from '../files/schemas.js';
import { SharesService } from './shares.service.js';

const shareSchema = z.object({
  id: z.uuid(),
  nodeId: z.uuid(),
  permission: z.enum(['view', 'download']),
  passwordProtected: z.boolean(),
  expiresAt: z.iso.datetime().nullable(),
  downloadCount: z.number().int(),
  createdAt: z.iso.datetime(),
});
const createdShare = shareSchema.extend({ token: z.string() });
const createShareRequest = z.object({
  nodeId: z.uuid(),
  permission: z.enum(['view', 'download']).default('download'),
  password: z.string().min(8).max(128).optional(),
  expiresAt: z.iso.datetime().optional(),
});
const listQuery = z.object({ nodeId: z.uuid() });
const tokenParam = z.string().regex(/^[\w-]{32}$/);
const publicDownloadQuery = z.object({ itemId: z.uuid().optional() });
const publicShare = z.object({
  permission: z.enum(['view', 'download']),
  node: nodeSchema,
  children: z.array(nodeSchema),
});

@ApiTags('shares')
@ApiBearerAuth('bearer')
@Controller('v1/shares')
@UseGuards(AuthGuard)
export class SharesController {
  constructor(private readonly shares: SharesService) {}

  @Post()
  @ApiCreatedResponse({ standardSchema: createdShare })
  create(
    @CurrentPrincipal() principal: Principal,
    @Body({ schema: createShareRequest }) body: z.infer<typeof createShareRequest>,
  ) {
    return this.shares.create(principal.userId, body);
  }

  @Get()
  @ApiOkResponse({ standardSchema: z.object({ items: z.array(shareSchema) }) })
  async list(
    @CurrentPrincipal() principal: Principal,
    @Query({ schema: listQuery }) query: z.infer<typeof listQuery>,
  ) {
    return { items: await this.shares.list(principal.userId, query.nodeId) };
  }

  @Delete(':id')
  @HttpCode(204)
  @ApiNoContentResponse()
  async revoke(
    @CurrentPrincipal() principal: Principal,
    @Param('id', { schema: idParam }) id: string,
  ) {
    await this.shares.revoke(principal.userId, id);
  }
}

/** Publiczny dostęp przez link; hasło linku w nagłówku `X-Share-Password` (nie w adresie — logi, historia). */
@ApiTags('public-shares')
@Controller('v1/public/shares')
@UseGuards(AuthGuard)
@Public()
export class PublicSharesController {
  constructor(private readonly shares: SharesService) {}

  @Get(':token')
  @ApiOkResponse({ standardSchema: publicShare })
  describe(
    @Param('token', { schema: tokenParam }) token: string,
    @Headers('x-share-password') password: string | undefined,
  ) {
    return this.shares.describe(token, password);
  }

  @Get(':token/content')
  @ApiOkResponse({ description: 'Treść pliku' })
  @ApiPartialContentResponse({ description: 'Zakres bajtów (nagłówek Range)' })
  async download(
    @Param('token', { schema: tokenParam }) token: string,
    @Query({ schema: publicDownloadQuery }) query: z.infer<typeof publicDownloadQuery>,
    @Headers('x-share-password') password: string | undefined,
    @Headers('range') range: string | undefined,
    @Res() reply: FastifyReply,
  ): Promise<void> {
    await sendDownload(reply, await this.shares.download(token, password, query.itemId, range));
  }
}
