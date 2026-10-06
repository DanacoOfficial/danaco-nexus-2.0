import {
  Body,
  Controller,
  Get,
  HttpCode,
  Inject,
  Param,
  Post,
  Query,
  Req,
  Res,
} from '@nestjs/common';
import { ApiFoundResponse, ApiOkResponse, ApiTags } from '@nestjs/swagger';
import type { FastifyReply, FastifyRequest } from 'fastify';
import { z } from 'zod';
import { APP_CONFIG, type AppConfig } from '../config/config.js';
import type { RequestContext } from '../audit/audit.service.js';
import { RequestInfo } from '../tokens/auth.guard.js';
import { deviceSchema, loginResponse } from '../auth/schemas.js';
import { deliverTokens } from '../auth/token-transport.js';
import { OAuthService } from './oauth.service.js';
import { OAUTH_PROVIDER_IDS, type OAuthProviderId } from './providers.js';

const providerParam = z.enum(OAUTH_PROVIDER_IDS);
const callbackParameters = z.record(z.string(), z.string().max(4096));
const providersResponse = z.object({ providers: z.array(z.enum(OAUTH_PROVIDER_IDS)) });
const exchangeRequest = z.object({ code: z.string().min(20).max(100), device: deviceSchema });

@ApiTags('auth')
@Controller('v1/auth/oauth')
export class OAuthController {
  constructor(
    private readonly oauth: OAuthService,
    @Inject(APP_CONFIG) private readonly config: AppConfig,
  ) {}

  @Get('providers')
  @ApiOkResponse({ standardSchema: providersResponse })
  providers(): z.infer<typeof providersResponse> {
    return { providers: this.oauth.enabledProviders() };
  }

  @Get(':provider/start')
  @ApiFoundResponse({ description: 'Przekierowanie do strony logowania dostawcy' })
  async start(
    @Param('provider', { schema: providerParam }) provider: OAuthProviderId,
    @RequestInfo() context: RequestContext,
    @Res() reply: FastifyReply,
  ): Promise<void> {
    await reply.redirect((await this.oauth.start(provider, context)).href, 302);
  }

  @Get(':provider/callback')
  @ApiFoundResponse({ description: 'Przekierowanie do portalu z jednorazowym kodem' })
  async callback(
    @Param('provider', { schema: providerParam }) provider: OAuthProviderId,
    @Query({ schema: callbackParameters }) query: Record<string, string>,
    @RequestInfo() context: RequestContext,
    @Res() reply: FastifyReply,
  ): Promise<void> {
    await reply.redirect((await this.oauth.callback(provider, query, context)).href, 302);
  }

  /** Apple (response_mode=form_post). Przekierowanie 303 zamienia POST na GET portalu. */
  @Post(':provider/callback')
  @ApiFoundResponse({ description: 'Przekierowanie do portalu z jednorazowym kodem' })
  async formCallback(
    @Param('provider', { schema: providerParam }) provider: OAuthProviderId,
    @Body({ schema: callbackParameters }) body: Record<string, string>,
    @RequestInfo() context: RequestContext,
    @Res() reply: FastifyReply,
  ): Promise<void> {
    await reply.redirect((await this.oauth.callback(provider, body, context)).href, 303);
  }

  @Post('exchange')
  @HttpCode(200)
  @ApiOkResponse({ standardSchema: loginResponse })
  async exchange(
    @Body({ schema: exchangeRequest }) body: z.infer<typeof exchangeRequest>,
    @RequestInfo() context: RequestContext,
    @Req() request: FastifyRequest,
    @Res({ passthrough: true }) reply: FastifyReply,
  ): Promise<z.infer<typeof loginResponse>> {
    const outcome = await this.oauth.exchange(body.code, body.device, context);
    if (outcome.mfaRequired) return outcome;
    return {
      mfaRequired: false,
      tokens: deliverTokens(request, reply, outcome.tokens, this.config.REFRESH_TOKEN_TTL_SECONDS),
    };
  }
}
