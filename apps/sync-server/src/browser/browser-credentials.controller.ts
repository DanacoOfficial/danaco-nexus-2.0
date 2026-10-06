import { Body, Controller, Get, Header, HttpCode, Post, Res, UseGuards } from '@nestjs/common';
import { ApiBearerAuth, ApiOkResponse, ApiTags } from '@nestjs/swagger';
import type { FastifyReply } from 'fastify';
import { z } from 'zod';
import type { RequestContext } from '../audit/audit.service.js';
import { deviceSchema } from '../auth/schemas.js';
import { RATE_LIMITS, RateLimiter, clientKey } from '../rate-limit/rate-limiter.js';
import { Auth, AuthGuard, RequestInfo, RequireScope } from '../tokens/auth.guard.js';
import type { AccessTokenClaims } from '../tokens/token.service.js';
import { BrowserCredentialsService, OAuthTokenError } from './browser-credentials.service.js';

const credentialRequest = z.object({ device: deviceSchema });
const credentialResponse = z.object({
  credential: z.string(),
  accountId: z.uuid(),
  email: z.email(),
  sessionId: z.uuid(),
});
const tokenForm = z.looseObject({
  grant_type: z.string().max(64).optional(),
  refresh_token: z.string().max(256).optional(),
  scope: z.string().max(2048).optional(),
});

@ApiTags('browser')
@Controller()
export class BrowserCredentialsController {
  constructor(
    private readonly credentials: BrowserCredentialsService,
    private readonly limiter: RateLimiter,
  ) {}

  /** Poświadczenie dla przeglądarki Nexus One po zalogowaniu na stronie `nexus://signin` (ADR-0023). */
  @Post('v1/me/browser-credentials')
  @HttpCode(201)
  @ApiBearerAuth('bearer')
  @UseGuards(AuthGuard)
  @RequireScope('account')
  @ApiOkResponse({ standardSchema: credentialResponse })
  issue(
    @Auth() auth: AccessTokenClaims,
    @Body({ schema: credentialRequest }) body: z.infer<typeof credentialRequest>,
    @RequestInfo() context: RequestContext,
  ): Promise<z.infer<typeof credentialResponse>> {
    return this.credentials.issue(auth, body.device, context);
  }

  /** Punkt wymiany tokenów w formacie Google OAuth 2.0 — adres `GaiaUrls::oauth2_token_url()`. */
  @Post('oauth2/v4/token')
  @Header('cache-control', 'no-store')
  async token(
    @Body({ schema: tokenForm }) body: z.infer<typeof tokenForm>,
    @RequestInfo() context: RequestContext,
    @Res() reply: FastifyReply,
  ): Promise<void> {
    await this.limiter.consume(RATE_LIMITS.refresh, clientKey(context));
    try {
      await reply
        .status(200)
        .send(await this.credentials.exchange(body.grant_type, body.refresh_token, body.scope));
    } catch (error) {
      if (!(error instanceof OAuthTokenError)) throw error;
      await reply.status(error.status).send({ error: error.error });
    }
  }

  /** Profil konta w formacie `oauth2/v1/userinfo` dla `AccountFetcherService` przeglądarki. */
  @Get('oauth2/v1/userinfo')
  @ApiBearerAuth('bearer')
  @UseGuards(AuthGuard)
  @RequireScope('account')
  userInfo(@Auth() auth: AccessTokenClaims) {
    return this.credentials.userInfo(auth.userId);
  }
}
