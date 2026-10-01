import {
  Body,
  Controller,
  Delete,
  Get,
  Header,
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
  ApiCreatedResponse,
  ApiFoundResponse,
  ApiNoContentResponse,
  ApiOkResponse,
  ApiTags,
} from '@nestjs/swagger';
import type { FastifyReply } from 'fastify';
import { z } from 'zod';
import type { RequestContext } from '../audit/audit.service.js';
import { Auth, AuthGuard, RequestInfo, RequireScope } from '../tokens/auth.guard.js';
import type { AccessTokenClaims } from '../tokens/token.service.js';
import { idParam } from '../me/schemas.js';
import { OrganizationsService } from './organizations.service.js';
import { SsoService } from './sso.service.js';

const role = z.enum(['owner', 'admin', 'member']);
const domain = z
  .string()
  .toLowerCase()
  .regex(/^(?=.{4,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$/, 'nazwa domeny');
const createOrganizationRequest = z.object({
  name: z.string().trim().min(2).max(120),
  slug: z.string().regex(/^[a-z0-9](?:[a-z0-9-]{1,48}[a-z0-9])$/),
});
const organizationResponse = z.object({
  id: z.uuid(),
  slug: z.string(),
  name: z.string(),
  role,
  domain: z.string().nullable(),
  domainVerified: z.boolean(),
  domainVerificationRecord: z.object({ name: z.string(), value: z.string() }).nullable(),
});
const organizationsResponse = z.object({
  items: z.array(z.object({ id: z.uuid(), slug: z.string(), name: z.string(), role })),
});
const membersResponse = z.object({
  items: z.array(z.object({ userId: z.uuid(), email: z.string(), displayName: z.string(), role })),
});
const connectionRequest = z.discriminatedUnion('protocol', [
  z.object({
    protocol: z.literal('oidc'),
    issuer: z.url(),
    clientId: z.string().min(1).max(256),
    clientSecret: z.string().min(1).max(1024),
  }),
  z.object({
    protocol: z.literal('saml'),
    entryPoint: z.url(),
    idpIssuer: z.string().min(1).max(512),
    idpCert: z.string().min(100).max(16_384),
  }),
]);
const connectionItem = z.object({
  id: z.uuid(),
  protocol: z.enum(['oidc', 'saml']),
  enabled: z.boolean(),
});
const connectionsResponse = z.object({ items: z.array(connectionItem) });
const discoverRequest = z.object({ email: z.email().max(254) });
const discoverResponse = z.object({
  connection: z.object({ connectionId: z.uuid(), protocol: z.string() }).nullable(),
});
const callbackParameters = z.record(z.string(), z.string().max(4096));
const samlPost = z.looseObject({
  SAMLResponse: z
    .string()
    .min(1)
    .max(512 * 1024),
});

@ApiTags('organizations')
@ApiBearerAuth('bearer')
@Controller('v1/organizations')
@UseGuards(AuthGuard)
@RequireScope('account')
export class OrganizationsController {
  constructor(private readonly organizations: OrganizationsService) {}

  @Get()
  @ApiOkResponse({ standardSchema: organizationsResponse })
  async list(@Auth() auth: AccessTokenClaims): Promise<z.infer<typeof organizationsResponse>> {
    return { items: await this.organizations.listForUser(auth.userId) };
  }

  @Post()
  @ApiCreatedResponse({ standardSchema: organizationResponse })
  create(
    @Auth() auth: AccessTokenClaims,
    @Body({ schema: createOrganizationRequest }) body: z.infer<typeof createOrganizationRequest>,
  ) {
    return this.organizations.create(auth.userId, body.name, body.slug);
  }

  @Get(':id')
  @ApiOkResponse({ standardSchema: organizationResponse })
  get(@Auth() auth: AccessTokenClaims, @Param('id', { schema: idParam }) id: string) {
    return this.organizations.get(auth.userId, id);
  }

  @Put(':id/domain')
  @ApiOkResponse({ standardSchema: organizationResponse })
  setDomain(
    @Auth() auth: AccessTokenClaims,
    @Param('id', { schema: idParam }) id: string,
    @Body({ schema: z.object({ domain }) }) body: { domain: string },
    @RequestInfo() context: RequestContext,
  ) {
    return this.organizations.setDomain(auth.userId, id, body.domain, context);
  }

  @Post(':id/domain/verify')
  @HttpCode(200)
  @ApiOkResponse({ standardSchema: organizationResponse })
  verifyDomain(
    @Auth() auth: AccessTokenClaims,
    @Param('id', { schema: idParam }) id: string,
    @RequestInfo() context: RequestContext,
  ) {
    return this.organizations.verifyDomain(auth.userId, id, context);
  }

  @Get(':id/members')
  @ApiOkResponse({ standardSchema: membersResponse })
  async members(
    @Auth() auth: AccessTokenClaims,
    @Param('id', { schema: idParam }) id: string,
  ): Promise<z.infer<typeof membersResponse>> {
    return { items: await this.organizations.members(auth.userId, id) };
  }

  @Patch(':id/members/:userId')
  @HttpCode(204)
  @ApiNoContentResponse()
  async setRole(
    @Auth() auth: AccessTokenClaims,
    @Param('id', { schema: idParam }) id: string,
    @Param('userId', { schema: idParam }) memberId: string,
    @Body({ schema: z.object({ role }) }) body: { role: z.infer<typeof role> },
    @RequestInfo() context: RequestContext,
  ): Promise<void> {
    await this.organizations.setRole(auth.userId, id, memberId, body.role, context);
  }

  @Delete(':id/members/:userId')
  @HttpCode(204)
  @ApiNoContentResponse()
  async removeMember(
    @Auth() auth: AccessTokenClaims,
    @Param('id', { schema: idParam }) id: string,
    @Param('userId', { schema: idParam }) memberId: string,
    @RequestInfo() context: RequestContext,
  ): Promise<void> {
    await this.organizations.removeMember(auth.userId, id, memberId, context);
  }

  @Get(':id/sso')
  @ApiOkResponse({ standardSchema: connectionsResponse })
  async connections(
    @Auth() auth: AccessTokenClaims,
    @Param('id', { schema: idParam }) id: string,
  ): Promise<z.infer<typeof connectionsResponse>> {
    return { items: await this.organizations.listConnections(auth.userId, id) };
  }

  @Post(':id/sso')
  @ApiCreatedResponse({ standardSchema: connectionItem })
  createConnection(
    @Auth() auth: AccessTokenClaims,
    @Param('id', { schema: idParam }) id: string,
    @Body({ schema: connectionRequest }) body: z.infer<typeof connectionRequest>,
    @RequestInfo() context: RequestContext,
  ) {
    return this.organizations.createConnection(auth.userId, id, body, context);
  }

  @Patch(':id/sso/:connectionId')
  @HttpCode(204)
  @ApiNoContentResponse()
  async setConnectionEnabled(
    @Auth() auth: AccessTokenClaims,
    @Param('id', { schema: idParam }) id: string,
    @Param('connectionId', { schema: idParam }) connectionId: string,
    @Body({ schema: z.object({ enabled: z.boolean() }) }) body: { enabled: boolean },
    @RequestInfo() context: RequestContext,
  ): Promise<void> {
    await this.organizations.setConnectionEnabled(
      auth.userId,
      id,
      connectionId,
      body.enabled,
      context,
    );
  }
}

@ApiTags('auth')
@Controller('v1/auth/sso')
export class SsoController {
  constructor(private readonly sso: SsoService) {}

  @Post('discover')
  @HttpCode(200)
  @ApiOkResponse({ standardSchema: discoverResponse })
  async discover(
    @Body({ schema: discoverRequest }) body: z.infer<typeof discoverRequest>,
  ): Promise<z.infer<typeof discoverResponse>> {
    return { connection: await this.sso.discover(body.email) };
  }

  @Get(':connectionId/start')
  @ApiFoundResponse({ description: 'Przekierowanie do IdP organizacji' })
  async start(
    @Param('connectionId', { schema: idParam }) connectionId: string,
    @Res() reply: FastifyReply,
  ): Promise<void> {
    await reply.redirect((await this.sso.start(connectionId)).href, 302);
  }

  @Get(':connectionId/oidc/callback')
  @ApiFoundResponse({ description: 'Przekierowanie do portalu z jednorazowym kodem' })
  async oidcCallback(
    @Param('connectionId', { schema: idParam }) connectionId: string,
    @Query({ schema: callbackParameters }) query: Record<string, string>,
    @RequestInfo() context: RequestContext,
    @Res() reply: FastifyReply,
  ): Promise<void> {
    await reply.redirect((await this.sso.oidcCallback(connectionId, query, context)).href, 302);
  }

  /** Assertion Consumer Service (HTTP-POST binding). */
  @Post(':connectionId/saml/acs')
  @ApiFoundResponse({ description: 'Przekierowanie do portalu z jednorazowym kodem' })
  async acs(
    @Param('connectionId', { schema: idParam }) connectionId: string,
    @Body({ schema: samlPost }) body: z.infer<typeof samlPost>,
    @RequestInfo() context: RequestContext,
    @Res() reply: FastifyReply,
  ): Promise<void> {
    const target = await this.sso.samlAssertion(connectionId, body.SAMLResponse, context);
    await reply.redirect(target.href, 303);
  }

  @Get(':connectionId/saml/metadata')
  @Header('content-type', 'application/samlmetadata+xml')
  @ApiOkResponse({ description: 'Metadane SP SAML 2.0' })
  metadata(@Param('connectionId', { schema: idParam }) connectionId: string): Promise<string> {
    return this.sso.samlMetadata(connectionId);
  }
}
