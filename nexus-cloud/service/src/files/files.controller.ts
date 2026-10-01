import {
  Body,
  Controller,
  Delete,
  Get,
  Headers,
  HttpCode,
  Param,
  Patch,
  Post,
  Put,
  Query,
  Res,
  UseGuards,
} from '@nestjs/common';
import {
  ApiBearerAuth,
  ApiConsumes,
  ApiCreatedResponse,
  ApiNoContentResponse,
  ApiOkResponse,
  ApiPartialContentResponse,
  ApiTags,
} from '@nestjs/swagger';
import type { FastifyReply } from 'fastify';
import { z } from 'zod';
import { AuthGuard, CurrentPrincipal, type Principal } from '../auth/auth.guard.js';
import { PlansService } from '../plans/plans.service.js';
import { NodesService, presentNode } from './nodes.service.js';
import { UploadsService } from './uploads.service.js';
import { VersionsService } from './versions.service.js';
import {
  createUploadRequest,
  idParam,
  nodeListSchema,
  nodeSchema,
  sendDownload,
  uploadSchema,
  versionListSchema,
} from './schemas.js';

const listQuery = z.object({ parentId: z.uuid().optional() });
const createFolderRequest = z.object({
  parentId: z.uuid().nullable().default(null),
  name: z.string().min(1).max(255),
});
const updateRequest = z
  .object({ name: z.string().min(1).max(255).optional(), parentId: z.uuid().nullable().optional() })
  .refine(
    (value) => value.name !== undefined || value.parentId !== undefined,
    'Podaj nazwę albo folder docelowy',
  );
const downloadQuery = z.object({ versionId: z.uuid().optional() });
const usageResponse = z.object({
  usedBytes: z.number().int(),
  limitBytes: z.number().int(),
  maxFileBytes: z.number().int(),
});
const completedUpload = nodeSchema.extend({ sha256: z.string() });
const partResponse = z.object({ partNumber: z.number().int(), sha256: z.string() });
const partNumberParam = z.coerce.number().int().min(1).max(10_000);

@ApiTags('files')
@ApiBearerAuth('bearer')
@Controller('v1')
@UseGuards(AuthGuard)
export class FilesController {
  constructor(
    private readonly nodes: NodesService,
    private readonly versions: VersionsService,
    private readonly plans: PlansService,
  ) {}

  @Get('nodes')
  @ApiOkResponse({ standardSchema: nodeListSchema })
  async list(
    @CurrentPrincipal() principal: Principal,
    @Query({ schema: listQuery }) query: z.infer<typeof listQuery>,
  ) {
    return { items: await this.nodes.list(principal.userId, query.parentId ?? null) };
  }

  @Post('folders')
  @ApiCreatedResponse({ standardSchema: nodeSchema })
  createFolder(
    @CurrentPrincipal() principal: Principal,
    @Body({ schema: createFolderRequest }) body: z.infer<typeof createFolderRequest>,
  ) {
    return this.nodes.createFolder(principal.userId, body.parentId, body.name);
  }

  @Get('nodes/:id')
  @ApiOkResponse({ standardSchema: nodeSchema })
  async get(
    @CurrentPrincipal() principal: Principal,
    @Param('id', { schema: idParam }) id: string,
  ) {
    return presentNode(await this.nodes.get(principal.userId, id));
  }

  @Patch('nodes/:id')
  @ApiOkResponse({ standardSchema: nodeSchema })
  update(
    @CurrentPrincipal() principal: Principal,
    @Param('id', { schema: idParam }) id: string,
    @Body({ schema: updateRequest }) body: z.infer<typeof updateRequest>,
  ) {
    return this.nodes.update(principal.userId, id, body);
  }

  /** Przeniesienie do kosza (z poddrzewem); trwałe usunięcie — `DELETE /v1/trash/:id`. */
  @Delete('nodes/:id')
  @HttpCode(204)
  @ApiNoContentResponse()
  async trash(
    @CurrentPrincipal() principal: Principal,
    @Param('id', { schema: idParam }) id: string,
  ) {
    await this.nodes.trash(principal.userId, id);
  }

  @Get('trash')
  @ApiOkResponse({ standardSchema: nodeListSchema })
  async listTrash(@CurrentPrincipal() principal: Principal) {
    return { items: await this.nodes.listTrash(principal.userId) };
  }

  @Post('trash/:id/restore')
  @HttpCode(200)
  @ApiOkResponse({ standardSchema: nodeSchema })
  restore(@CurrentPrincipal() principal: Principal, @Param('id', { schema: idParam }) id: string) {
    return this.nodes.restore(principal.userId, id);
  }

  @Delete('trash/:id')
  @HttpCode(204)
  @ApiNoContentResponse()
  async deletePermanently(
    @CurrentPrincipal() principal: Principal,
    @Param('id', { schema: idParam }) id: string,
  ) {
    await this.nodes.deletePermanently(principal.userId, id);
  }

  @Get('nodes/:id/versions')
  @ApiOkResponse({ standardSchema: versionListSchema })
  async listVersions(
    @CurrentPrincipal() principal: Principal,
    @Param('id', { schema: idParam }) id: string,
  ) {
    return { items: await this.versions.list(principal.userId, id) };
  }

  @Post('nodes/:id/versions/:versionId/restore')
  @HttpCode(200)
  @ApiOkResponse({ standardSchema: versionListSchema })
  async restoreVersion(
    @CurrentPrincipal() principal: Principal,
    @Param('id', { schema: idParam }) id: string,
    @Param('versionId', { schema: idParam }) versionId: string,
  ) {
    const limits = await this.plans.limits(principal.plan);
    return {
      items: await this.versions.restore(
        principal.userId,
        id,
        versionId,
        limits.fileVersionsRetentionDays,
      ),
    };
  }

  @Get('nodes/:id/content')
  @ApiOkResponse({ description: 'Treść pliku' })
  @ApiPartialContentResponse({ description: 'Zakres bajtów (nagłówek Range)' })
  async download(
    @CurrentPrincipal() principal: Principal,
    @Param('id', { schema: idParam }) id: string,
    @Query({ schema: downloadQuery }) query: z.infer<typeof downloadQuery>,
    @Headers('range') range: string | undefined,
    @Res() reply: FastifyReply,
  ): Promise<void> {
    await sendDownload(
      reply,
      await this.versions.download(principal.userId, id, query.versionId, range),
    );
  }

  @Get('usage')
  @ApiOkResponse({ standardSchema: usageResponse })
  async usage(@CurrentPrincipal() principal: Principal) {
    const limits = await this.plans.limits(principal.plan);
    return {
      usedBytes: await this.nodes.usage(principal.userId),
      limitBytes: limits.cloudStorageBytes,
      maxFileBytes: limits.cloudMaxFileBytes,
    };
  }
}

@ApiTags('uploads')
@ApiBearerAuth('bearer')
@Controller('v1/uploads')
@UseGuards(AuthGuard)
export class UploadsController {
  constructor(private readonly uploads: UploadsService) {}

  @Post()
  @ApiCreatedResponse({ standardSchema: uploadSchema })
  create(
    @CurrentPrincipal() principal: Principal,
    @Body({ schema: createUploadRequest }) body: z.infer<typeof createUploadRequest>,
  ) {
    return this.uploads.create(principal, body);
  }

  @Get(':id')
  @ApiOkResponse({ standardSchema: uploadSchema })
  status(@CurrentPrincipal() principal: Principal, @Param('id', { schema: idParam }) id: string) {
    return this.uploads.status(principal.userId, id);
  }

  @Put(':id/parts/:partNumber')
  @ApiConsumes('application/octet-stream')
  @ApiOkResponse({ standardSchema: partResponse })
  putPart(
    @CurrentPrincipal() principal: Principal,
    @Param('id', { schema: idParam }) id: string,
    @Param('partNumber', { schema: partNumberParam }) partNumber: number,
    @Body() body: Buffer,
  ) {
    return this.uploads.putPart(
      principal.userId,
      id,
      partNumber,
      Buffer.isBuffer(body) ? body : Buffer.alloc(0),
    );
  }

  @Post(':id/complete')
  @HttpCode(201)
  @ApiCreatedResponse({ standardSchema: completedUpload })
  complete(@CurrentPrincipal() principal: Principal, @Param('id', { schema: idParam }) id: string) {
    return this.uploads.complete(principal, id);
  }

  @Delete(':id')
  @HttpCode(204)
  @ApiNoContentResponse()
  async abort(
    @CurrentPrincipal() principal: Principal,
    @Param('id', { schema: idParam }) id: string,
  ) {
    await this.uploads.abort(principal.userId, id);
  }
}
