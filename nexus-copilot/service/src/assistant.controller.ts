import {
  Body,
  Controller,
  Delete,
  Get,
  Headers,
  HttpCode,
  Param,
  Post,
  Put,
  UseGuards,
} from '@nestjs/common';
import {
  ApiBearerAuth,
  ApiConsumes,
  ApiNoContentResponse,
  ApiOkResponse,
  ApiTags,
} from '@nestjs/swagger';
import { z } from 'zod';
import { AuthGuard, CurrentPrincipal, type Principal } from './auth/auth.guard.js';
import { PROVIDER_IDS, type ProviderId } from './config/config.js';
import { ModelGateway } from './gateway/model-gateway.js';
import { ProviderKeysService } from './keys/provider-keys.service.js';
import { UsageService } from './usage/usage.service.js';
import { DOCUMENT_TYPES, DocumentsService } from './documents/documents.service.js';

const providerParam = z.enum(PROVIDER_IDS);
const providerSchema = z.object({
  id: z.enum(PROVIDER_IDS),
  available: z.boolean(),
  serverKey: z.boolean(),
  userKey: z.boolean(),
  local: z.boolean(),
});
const keySchema = z.object({
  provider: z.string(),
  keyHint: z.string(),
  createdAt: z.iso.datetime(),
});
const putKeyRequest = z.object({ apiKey: z.string().trim().min(8).max(512) });
const usageSchema = z.object({
  periodStart: z.iso.date(),
  usedTokens: z.number().int(),
  limitTokens: z.number().int(),
  requests: z.number().int(),
});
const documentSchema = z.object({
  text: z.string(),
  chars: z.number().int(),
  truncated: z.boolean(),
  pages: z.number().int().nullable(),
});

@ApiTags('assistant')
@ApiBearerAuth('bearer')
@Controller('v1/assistant')
@UseGuards(AuthGuard)
export class AssistantController {
  constructor(
    private readonly gateway: ModelGateway,
    private readonly keys: ProviderKeysService,
    private readonly usage: UsageService,
    private readonly documents: DocumentsService,
  ) {}

  @Get('providers')
  @ApiOkResponse({ standardSchema: z.object({ items: z.array(providerSchema) }) })
  async providers(@CurrentPrincipal() principal: Principal) {
    return { items: await this.gateway.availability(principal.userId) };
  }

  @Get('keys')
  @ApiOkResponse({ standardSchema: z.object({ items: z.array(keySchema) }) })
  async listKeys(@CurrentPrincipal() principal: Principal) {
    return { items: await this.keys.list(principal.userId) };
  }

  @Put('keys/:provider')
  @ApiOkResponse({ standardSchema: z.object({ provider: z.string(), keyHint: z.string() }) })
  putKey(
    @CurrentPrincipal() principal: Principal,
    @Param('provider', { schema: providerParam }) provider: ProviderId,
    @Body({ schema: putKeyRequest }) body: z.infer<typeof putKeyRequest>,
  ) {
    return this.keys.put(principal.userId, provider, body.apiKey);
  }

  @Delete('keys/:provider')
  @HttpCode(204)
  @ApiNoContentResponse()
  async removeKey(
    @CurrentPrincipal() principal: Principal,
    @Param('provider', { schema: providerParam }) provider: ProviderId,
  ) {
    await this.keys.remove(principal.userId, provider);
  }

  @Get('usage')
  @ApiOkResponse({ standardSchema: usageSchema })
  usageSummary(@CurrentPrincipal() principal: Principal) {
    return this.usage.summary(principal.userId, principal.plan);
  }

  /** Treść dokumentu jako surowe bajty z typem MIME w `Content-Type` (PDF, DOCX, tekst, Markdown, HTML). */
  @Post('documents')
  @HttpCode(200)
  @ApiConsumes(...Object.values(DOCUMENT_TYPES))
  @ApiOkResponse({ standardSchema: documentSchema })
  extract(@Body() body: unknown, @Headers('content-type') contentType: string) {
    return this.documents.extract(Buffer.isBuffer(body) ? body : Buffer.alloc(0), contentType);
  }
}
