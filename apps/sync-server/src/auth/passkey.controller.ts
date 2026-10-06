import {
  Body,
  Controller,
  Delete,
  Get,
  HttpCode,
  Inject,
  Param,
  Patch,
  Post,
  Req,
  Res,
  UseGuards,
} from '@nestjs/common';
import {
  ApiBearerAuth,
  ApiCreatedResponse,
  ApiNoContentResponse,
  ApiOkResponse,
  ApiTags,
} from '@nestjs/swagger';
import type { FastifyReply, FastifyRequest } from 'fastify';
import type { z } from 'zod';
import { APP_CONFIG, type AppConfig } from '../config/config.js';
import type { RequestContext } from '../audit/audit.service.js';
import { Auth, AuthGuard, RequestInfo, RequireScope } from '../tokens/auth.guard.js';
import type { AccessTokenClaims } from '../tokens/token.service.js';
import { passwordConfirmRequest, idParam } from '../me/schemas.js';
import { AccountService } from './account.service.js';
import { PasskeyService } from './passkey.service.js';
import {
  mfaChallengeRequest,
  mfaPasskeyRequest,
  passkeyItem,
  passkeyLoginOptionsResponse,
  passkeyLoginRequest,
  passkeysResponse,
  registerPasskeyRequest,
  renamePasskeyRequest,
  webauthnOptions,
} from './passkey.schemas.js';
import { tokenResponse } from './schemas.js';
import { deliverTokens } from './token-transport.js';

type Options = z.infer<typeof webauthnOptions>;

@ApiTags('auth')
@Controller('v1/auth')
export class PasskeyAuthController {
  constructor(
    private readonly passkeys: PasskeyService,
    @Inject(APP_CONFIG) private readonly config: AppConfig,
  ) {}

  @Post('passkey/options')
  @HttpCode(200)
  @ApiOkResponse({ standardSchema: passkeyLoginOptionsResponse })
  async loginOptions(
    @RequestInfo() context: RequestContext,
  ): Promise<z.infer<typeof passkeyLoginOptionsResponse>> {
    const { ceremonyId, options } = await this.passkeys.loginOptions(context);
    return { ceremonyId, options: options as unknown as Options };
  }

  @Post('passkey')
  @HttpCode(200)
  @ApiOkResponse({ standardSchema: tokenResponse })
  async login(
    @Body({ schema: passkeyLoginRequest }) body: z.infer<typeof passkeyLoginRequest>,
    @RequestInfo() context: RequestContext,
    @Req() request: FastifyRequest,
    @Res({ passthrough: true }) reply: FastifyReply,
  ): Promise<z.infer<typeof tokenResponse>> {
    const pair = await this.passkeys.login(body.ceremonyId, body.response, body.device, context);
    return deliverTokens(request, reply, pair, this.config.REFRESH_TOKEN_TTL_SECONDS);
  }

  @Post('mfa/passkey/options')
  @HttpCode(200)
  @ApiOkResponse({ standardSchema: webauthnOptions })
  async mfaOptions(
    @Body({ schema: mfaChallengeRequest }) body: z.infer<typeof mfaChallengeRequest>,
  ): Promise<Options> {
    return (await this.passkeys.mfaOptions(body.challengeId)) as unknown as Options;
  }

  @Post('mfa/passkey')
  @HttpCode(200)
  @ApiOkResponse({ standardSchema: tokenResponse })
  async mfa(
    @Body({ schema: mfaPasskeyRequest }) body: z.infer<typeof mfaPasskeyRequest>,
    @RequestInfo() context: RequestContext,
    @Req() request: FastifyRequest,
    @Res({ passthrough: true }) reply: FastifyReply,
  ): Promise<z.infer<typeof tokenResponse>> {
    const pair = await this.passkeys.completeMfa(body.challengeId, body.response, context);
    return deliverTokens(request, reply, pair, this.config.REFRESH_TOKEN_TTL_SECONDS);
  }
}

@ApiTags('me')
@ApiBearerAuth('bearer')
@Controller('v1/me/passkeys')
@UseGuards(AuthGuard)
@RequireScope('account')
export class PasskeyManagementController {
  constructor(
    private readonly passkeys: PasskeyService,
    private readonly accounts: AccountService,
  ) {}

  @Get()
  @ApiOkResponse({ standardSchema: passkeysResponse })
  async list(@Auth() auth: AccessTokenClaims): Promise<z.infer<typeof passkeysResponse>> {
    return { items: await this.passkeys.list(auth.userId) };
  }

  @Post('options')
  @HttpCode(200)
  @ApiOkResponse({ standardSchema: webauthnOptions })
  async options(@Auth() auth: AccessTokenClaims): Promise<Options> {
    return (await this.passkeys.registrationOptions(auth.userId)) as unknown as Options;
  }

  @Post()
  @ApiCreatedResponse({ standardSchema: passkeyItem })
  register(
    @Auth() auth: AccessTokenClaims,
    @Body({ schema: registerPasskeyRequest }) body: z.infer<typeof registerPasskeyRequest>,
    @RequestInfo() context: RequestContext,
  ): Promise<z.infer<typeof passkeyItem>> {
    return this.passkeys.register(auth.userId, body.response, body.name, context);
  }

  @Patch(':id')
  @HttpCode(204)
  @ApiNoContentResponse()
  async rename(
    @Auth() auth: AccessTokenClaims,
    @Param('id', { schema: idParam }) id: string,
    @Body({ schema: renamePasskeyRequest }) body: z.infer<typeof renamePasskeyRequest>,
  ): Promise<void> {
    await this.passkeys.rename(auth.userId, id, body.name);
  }

  /** Usunięcie klucza obniża ochronę konta — wymaga hasła. */
  @Delete(':id')
  @HttpCode(204)
  @ApiNoContentResponse()
  async remove(
    @Auth() auth: AccessTokenClaims,
    @Param('id', { schema: idParam }) id: string,
    @Body({ schema: passwordConfirmRequest }) body: z.infer<typeof passwordConfirmRequest>,
    @RequestInfo() context: RequestContext,
  ): Promise<void> {
    await this.accounts.assertPassword(auth.userId, body.password);
    await this.passkeys.remove(auth.userId, id, context);
  }
}
