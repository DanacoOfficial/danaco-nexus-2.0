import {
  Body,
  Controller,
  Delete,
  Get,
  HttpCode,
  Param,
  Post,
  Put,
  UseGuards,
} from '@nestjs/common';
import {
  ApiBearerAuth,
  ApiCreatedResponse,
  ApiNoContentResponse,
  ApiOkResponse,
  ApiTags,
} from '@nestjs/swagger';
import { z } from 'zod';
import type { RequestContext } from '../audit/audit.service.js';
import { Auth, AuthGuard, RequestInfo, RequireScope } from '../tokens/auth.guard.js';
import type { AccessTokenClaims } from '../tokens/token.service.js';
import { idParam } from '../me/schemas.js';
import { FamiliesService } from './families.service.js';
import {
  organizationPolicies,
  ProfilePolicyService,
  sitePattern,
  type OrganizationPolicies,
} from './profile-policy.service.js';

const familyRole = z.enum(['parent', 'child']);
const familyResponse = z.object({
  id: z.uuid(),
  role: familyRole,
  members: z.array(
    z.object({ userId: z.uuid(), email: z.string(), displayName: z.string(), role: familyRole }),
  ),
});
const inviteRequest = z.object({
  email: z.email().max(254),
  role: familyRole,
  locale: z.enum(['pl', 'en']).default('pl'),
});
const acceptRequest = z.object({ token: z.string().min(20).max(128) });
const childSettingsRequest = z.object({
  mode: z.enum(['allowlist', 'blocklist']),
  allowedSites: z.array(sitePattern).max(1000),
  blockedSites: z.array(sitePattern).max(1000),
  safeSearch: z.boolean(),
});
const childSettingsResponse = childSettingsRequest.extend({ updatedAt: z.string().nullable() });
const profilePolicyResponse = z.object({
  kind: z.enum(['personal', 'business', 'family']),
  organization: z.object({ id: z.uuid(), name: z.string() }).nullable(),
  policies: z.record(z.string(), z.unknown()),
});

@ApiTags('families')
@ApiBearerAuth('bearer')
@Controller('v1/families')
@UseGuards(AuthGuard)
@RequireScope('account')
export class FamiliesController {
  constructor(private readonly families: FamiliesService) {}

  @Post()
  @ApiCreatedResponse({ standardSchema: familyResponse })
  create(@Auth() auth: AccessTokenClaims, @RequestInfo() context: RequestContext) {
    return this.families.create(auth.userId, context);
  }

  @Get('me')
  @ApiOkResponse({ standardSchema: familyResponse })
  get(@Auth() auth: AccessTokenClaims) {
    return this.families.get(auth.userId);
  }

  @Post('invitations')
  @HttpCode(204)
  @ApiNoContentResponse()
  async invite(
    @Auth() auth: AccessTokenClaims,
    @Body({ schema: inviteRequest }) body: z.infer<typeof inviteRequest>,
    @RequestInfo() context: RequestContext,
  ): Promise<void> {
    await this.families.invite(auth.userId, body.email, body.role, body.locale, context);
  }

  @Post('invitations/accept')
  @HttpCode(200)
  @ApiOkResponse({ standardSchema: familyResponse })
  accept(
    @Auth() auth: AccessTokenClaims,
    @Body({ schema: acceptRequest }) body: z.infer<typeof acceptRequest>,
    @RequestInfo() context: RequestContext,
  ) {
    return this.families.accept(auth.userId, body.token, context);
  }

  @Delete('members/:userId')
  @HttpCode(204)
  @ApiNoContentResponse()
  async remove(
    @Auth() auth: AccessTokenClaims,
    @Param('userId', { schema: idParam }) memberId: string,
    @RequestInfo() context: RequestContext,
  ): Promise<void> {
    await this.families.removeMember(auth.userId, memberId, context);
  }

  @Get('members/:userId/settings')
  @ApiOkResponse({ standardSchema: childSettingsResponse })
  settings(@Auth() auth: AccessTokenClaims, @Param('userId', { schema: idParam }) childId: string) {
    return this.families.childSettings(auth.userId, childId);
  }

  @Put('members/:userId/settings')
  @ApiOkResponse({ standardSchema: childSettingsResponse })
  setSettings(
    @Auth() auth: AccessTokenClaims,
    @Param('userId', { schema: idParam }) childId: string,
    @Body({ schema: childSettingsRequest }) body: z.infer<typeof childSettingsRequest>,
    @RequestInfo() context: RequestContext,
  ) {
    return this.families.setChildSettings(auth.userId, childId, body, context);
  }
}

@ApiTags('organizations')
@ApiBearerAuth('bearer')
@Controller('v1/organizations')
@UseGuards(AuthGuard)
@RequireScope('account')
export class OrganizationPoliciesController {
  constructor(private readonly policies: ProfilePolicyService) {}

  @Get(':id/browser-policies')
  @ApiOkResponse({ standardSchema: organizationPolicies })
  get(@Auth() auth: AccessTokenClaims, @Param('id', { schema: idParam }) id: string) {
    return this.policies.organizationPolicies(auth.userId, id);
  }

  @Put(':id/browser-policies')
  @ApiOkResponse({ standardSchema: organizationPolicies })
  set(
    @Auth() auth: AccessTokenClaims,
    @Param('id', { schema: idParam }) id: string,
    @Body({ schema: organizationPolicies }) body: OrganizationPolicies,
    @RequestInfo() context: RequestContext,
  ) {
    return this.policies.setOrganizationPolicies(auth.userId, id, body, context);
  }
}

/** Zasady profilu przeglądarki zalogowanej kontem (token przeglądarki, zakres `account`). */
@ApiTags('browser')
@ApiBearerAuth('bearer')
@Controller('v1/browser')
@UseGuards(AuthGuard)
@RequireScope('account')
export class ProfilePolicyController {
  constructor(private readonly policies: ProfilePolicyService) {}

  @Get('profile-policy')
  @ApiOkResponse({ standardSchema: profilePolicyResponse })
  get(@Auth() auth: AccessTokenClaims) {
    return this.policies.forUser(auth.userId);
  }
}
