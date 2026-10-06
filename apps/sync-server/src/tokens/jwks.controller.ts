import { Controller, Get, Header, Inject } from '@nestjs/common';
import { ApiOkResponse, ApiTags } from '@nestjs/swagger';
import { z } from 'zod';
import { APP_CONFIG, type AppConfig } from '../config/config.js';
import { SigningKeyService } from './signing-keys.service.js';
import { TOKEN_AUDIENCE } from './token.service.js';

const jwksSchema = z.object({
  keys: z.array(
    z.object({
      kty: z.string(),
      crv: z.string(),
      x: z.string(),
      y: z.string(),
      kid: z.string(),
      alg: z.string(),
      use: z.string(),
    }),
  ),
});

@ApiTags('discovery')
@Controller('.well-known')
export class JwksController {
  constructor(
    private readonly keys: SigningKeyService,
    @Inject(APP_CONFIG) private readonly config: AppConfig,
  ) {}

  /** Klucze publiczne do weryfikacji tokenów przez nexus-cloud, nexus-copilot i serwer aktualizacji. */
  @Get('jwks.json')
  @Header('cache-control', 'public, max-age=300')
  @ApiOkResponse({ standardSchema: jwksSchema })
  async jwks(): Promise<z.infer<typeof jwksSchema>> {
    return { keys: (await this.keys.publicJwks()) as z.infer<typeof jwksSchema>['keys'] };
  }

  @Get('nexus-configuration')
  @ApiOkResponse({
    standardSchema: z.object({
      issuer: z.url(),
      jwks_uri: z.url(),
      audience: z.string(),
      region: z.string(),
    }),
  })
  discovery() {
    return {
      issuer: this.config.PUBLIC_URL,
      jwks_uri: `${this.config.PUBLIC_URL}/.well-known/jwks.json`,
      audience: TOKEN_AUDIENCE,
      region: this.config.NEXUS_REGION,
    };
  }
}
