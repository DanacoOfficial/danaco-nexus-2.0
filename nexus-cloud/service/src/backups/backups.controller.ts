import { Body, Controller, Delete, Get, HttpCode, Param, Post, UseGuards } from '@nestjs/common';
import {
  ApiBearerAuth,
  ApiCreatedResponse,
  ApiNoContentResponse,
  ApiOkResponse,
  ApiTags,
} from '@nestjs/swagger';
import { z } from 'zod';
import { AuthGuard, CurrentPrincipal, type Principal } from '../auth/auth.guard.js';
import { idParam, uploadSchema } from '../files/schemas.js';
import { BackupsService } from './backups.service.js';

const backupSchema = z.object({
  id: z.uuid(),
  deviceName: z.string(),
  profileName: z.string(),
  nodeId: z.uuid(),
  size: z.number().int(),
  createdAt: z.iso.datetime(),
});
const target = z.object({
  deviceName: z.string().min(1).max(100),
  profileName: z.string().min(1).max(100),
});
const beginRequest = target.extend({ size: z.number().int().min(1) });

/**
 * Kopie zapasowe profilu przeglądarki: `POST /v1/backups` otwiera upload (części wysyłane przez
 * `/v1/uploads/:id/parts/:n`), `POST /v1/backups/:uploadId/commit` go kończy i rejestruje kopię.
 */
@ApiTags('backups')
@ApiBearerAuth('bearer')
@Controller('v1/backups')
@UseGuards(AuthGuard)
export class BackupsController {
  constructor(private readonly backups: BackupsService) {}

  @Post()
  @ApiCreatedResponse({ standardSchema: uploadSchema })
  begin(
    @CurrentPrincipal() principal: Principal,
    @Body({ schema: beginRequest }) body: z.infer<typeof beginRequest>,
  ) {
    return this.backups.begin(principal, body);
  }

  @Post(':uploadId/commit')
  @ApiCreatedResponse({ standardSchema: backupSchema })
  commit(
    @CurrentPrincipal() principal: Principal,
    @Param('uploadId', { schema: idParam }) uploadId: string,
    @Body({ schema: target }) body: z.infer<typeof target>,
  ) {
    return this.backups.commit(principal, uploadId, body);
  }

  @Get()
  @ApiOkResponse({ standardSchema: z.object({ items: z.array(backupSchema) }) })
  async list(@CurrentPrincipal() principal: Principal) {
    return { items: await this.backups.list(principal.userId) };
  }

  @Delete(':id')
  @HttpCode(204)
  @ApiNoContentResponse()
  async remove(
    @CurrentPrincipal() principal: Principal,
    @Param('id', { schema: idParam }) id: string,
  ) {
    await this.backups.remove(principal.userId, id);
  }
}
