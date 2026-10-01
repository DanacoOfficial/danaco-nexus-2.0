import { Body, Controller, HttpCode, Inject, Post, Req, Res } from '@nestjs/common';
import { ApiAcceptedResponse, ApiNoContentResponse, ApiOkResponse, ApiTags } from '@nestjs/swagger';
import type { FastifyReply, FastifyRequest } from 'fastify';
import type { z } from 'zod';
import { APP_CONFIG, type AppConfig } from '../config/config.js';
import { RequestInfo } from '../tokens/auth.guard.js';
import type { RequestContext } from '../audit/audit.service.js';
import { RATE_LIMITS, RateLimiter, clientKey } from '../rate-limit/rate-limiter.js';
import { SessionService } from '../sessions/session.service.js';
import { AccountService } from './account.service.js';
import {
  acceptedResponse,
  emailRequest,
  loginRequest,
  loginResponse,
  mfaCodeRequest,
  refreshRequest,
  registerRequest,
  resetPasswordRequest,
  tokenRequest,
  tokenResponse,
} from './schemas.js';
import { clearTokenCookies, deliverTokens, readRefreshToken } from './token-transport.js';

const ACCEPTED = { status: 'accepted' } as const;

@ApiTags('auth')
@Controller('v1/auth')
export class AuthController {
  constructor(
    private readonly accounts: AccountService,
    private readonly sessions: SessionService,
    private readonly limiter: RateLimiter,
    @Inject(APP_CONFIG) private readonly config: AppConfig,
  ) {}

  @Post('register')
  @HttpCode(202)
  @ApiAcceptedResponse({ standardSchema: acceptedResponse })
  async register(
    @Body({ schema: registerRequest }) body: z.infer<typeof registerRequest>,
    @RequestInfo() context: RequestContext,
  ): Promise<z.infer<typeof acceptedResponse>> {
    await this.accounts.register(body, context);
    return ACCEPTED;
  }

  @Post('verify-email')
  @HttpCode(204)
  @ApiNoContentResponse()
  async verifyEmail(
    @Body({ schema: tokenRequest }) body: z.infer<typeof tokenRequest>,
    @RequestInfo() context: RequestContext,
  ) {
    await this.accounts.verifyEmail(body.token, context);
  }

  @Post('verify-email/resend')
  @HttpCode(202)
  @ApiAcceptedResponse({ standardSchema: acceptedResponse })
  async resend(
    @Body({ schema: emailRequest }) body: z.infer<typeof emailRequest>,
    @RequestInfo() context: RequestContext,
  ) {
    await this.accounts.resendVerification(body.email, context);
    return ACCEPTED;
  }

  @Post('password/forgot')
  @HttpCode(202)
  @ApiAcceptedResponse({ standardSchema: acceptedResponse })
  async forgot(
    @Body({ schema: emailRequest }) body: z.infer<typeof emailRequest>,
    @RequestInfo() context: RequestContext,
  ) {
    await this.accounts.requestPasswordReset(body.email, context);
    return ACCEPTED;
  }

  @Post('password/reset')
  @HttpCode(204)
  @ApiNoContentResponse()
  async reset(
    @Body({ schema: resetPasswordRequest }) body: z.infer<typeof resetPasswordRequest>,
    @RequestInfo() context: RequestContext,
  ) {
    await this.accounts.resetPassword(body.token, body.password, context);
  }

  @Post('login')
  @HttpCode(200)
  @ApiOkResponse({ standardSchema: loginResponse })
  async login(
    @Body({ schema: loginRequest }) body: z.infer<typeof loginRequest>,
    @RequestInfo() context: RequestContext,
    @Req() request: FastifyRequest,
    @Res({ passthrough: true }) reply: FastifyReply,
  ): Promise<z.infer<typeof loginResponse>> {
    const outcome = await this.accounts.login(body.identifier, body.password, body.device, context);
    if (outcome.mfaRequired) return outcome;
    return {
      mfaRequired: false,
      tokens: deliverTokens(request, reply, outcome.tokens, this.config.REFRESH_TOKEN_TTL_SECONDS),
    };
  }

  @Post('mfa/totp')
  @HttpCode(200)
  @ApiOkResponse({ standardSchema: tokenResponse })
  async mfaTotp(
    @Body({ schema: mfaCodeRequest }) body: z.infer<typeof mfaCodeRequest>,
    @RequestInfo() context: RequestContext,
    @Req() request: FastifyRequest,
    @Res({ passthrough: true }) reply: FastifyReply,
  ): Promise<z.infer<typeof tokenResponse>> {
    const pair = await this.accounts.completeWithTotp(body.challengeId, body.code, context);
    return deliverTokens(request, reply, pair, this.config.REFRESH_TOKEN_TTL_SECONDS);
  }

  @Post('mfa/recovery')
  @HttpCode(200)
  @ApiOkResponse({ standardSchema: tokenResponse })
  async mfaRecovery(
    @Body({ schema: mfaCodeRequest }) body: z.infer<typeof mfaCodeRequest>,
    @RequestInfo() context: RequestContext,
    @Req() request: FastifyRequest,
    @Res({ passthrough: true }) reply: FastifyReply,
  ): Promise<z.infer<typeof tokenResponse>> {
    const pair = await this.accounts.completeWithRecoveryCode(body.challengeId, body.code, context);
    return deliverTokens(request, reply, pair, this.config.REFRESH_TOKEN_TTL_SECONDS);
  }

  @Post('token/refresh')
  @HttpCode(200)
  @ApiOkResponse({ standardSchema: tokenResponse })
  async refresh(
    @Body({ schema: refreshRequest }) body: z.infer<typeof refreshRequest>,
    @RequestInfo() context: RequestContext,
    @Req() request: FastifyRequest,
    @Res({ passthrough: true }) reply: FastifyReply,
  ): Promise<z.infer<typeof tokenResponse>> {
    await this.limiter.consume(RATE_LIMITS.refresh, clientKey(context));
    const pair = await this.sessions.refresh(readRefreshToken(request, body.refreshToken), context);
    return deliverTokens(request, reply, pair, this.config.REFRESH_TOKEN_TTL_SECONDS);
  }

  @Post('logout')
  @HttpCode(204)
  @ApiNoContentResponse()
  async logout(
    @Body({ schema: refreshRequest }) body: z.infer<typeof refreshRequest>,
    @RequestInfo() context: RequestContext,
    @Req() request: FastifyRequest,
    @Res({ passthrough: true }) reply: FastifyReply,
  ): Promise<void> {
    await this.sessions.logout(readRefreshToken(request, body.refreshToken), context);
    clearTokenCookies(reply);
  }
}
