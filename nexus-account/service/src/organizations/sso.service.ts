import { Inject, Injectable } from '@nestjs/common';
import { SAML, ValidateInResponseTo, type CacheProvider } from '@node-saml/node-saml';
import * as client from 'openid-client';
import { and, eq } from 'drizzle-orm';
import type { Redis } from 'ioredis';
import { APP_CONFIG, type AppConfig } from '../config/config.js';
import { DATABASE, type Database } from '../database/database.module.js';
import { subscriptions, userIdentities, users } from '../database/schema.js';
import { REDIS } from '../redis/redis.module.js';
import { newId } from '../common/ids.js';
import { DomainError } from '../common/problem.js';
import { AuditService, type RequestContext } from '../audit/audit.service.js';
import { OAuthService } from '../oauth/oauth.service.js';
import { OrganizationsService, type ConnectionSettings } from './organizations.service.js';

const STATE_TTL_SECONDS = 600;
const stateKey = (state: string) => `sso-state:${state}`;
const ssoFailed = () =>
  new DomainError('sso_failed', 401, 'Unauthorized', 'Logowanie kontem firmowym nie powiodło się');

interface PendingOidc {
  connectionId: string;
  codeVerifier: string;
  nonce: string;
}

interface SsoIdentity {
  subject: string;
  email: string | undefined;
  displayName: string | undefined;
}

/** Identyfikatory żądań SAML w Redis — walidacja InResponseTo działa przy wielu replikach usługi. */
class RedisSamlCache implements CacheProvider {
  constructor(
    private readonly redis: Redis,
    private readonly ttlSeconds: number,
  ) {}

  async saveAsync(key: string, value: string) {
    await this.redis.set(`saml-request:${key}`, value, 'EX', this.ttlSeconds);
    return { value, createdAt: Date.now() };
  }

  getAsync(key: string) {
    return this.redis.get(`saml-request:${key}`);
  }

  async removeAsync(key: string | null) {
    if (key === null) return null;
    return this.redis.getdel(`saml-request:${key}`);
  }
}

const text = (value: unknown): string | undefined =>
  typeof value === 'string' && value.trim().length > 0 ? value.trim() : undefined;

/**
 * Logowanie kontem firmowym (profile biznesowe): OIDC lub SAML 2.0 skonfigurowane przez
 * administratora organizacji. Adres z IdP musi należeć do potwierdzonej domeny organizacji —
 * IdP jednej firmy nie zaloguje na konto spoza jej domeny.
 */
@Injectable()
export class SsoService {
  private readonly oidcConfigurations = new Map<string, Promise<client.Configuration>>();

  constructor(
    @Inject(DATABASE) private readonly db: Database,
    @Inject(REDIS) private readonly redis: Redis,
    @Inject(APP_CONFIG) private readonly config: AppConfig,
    private readonly organizations: OrganizationsService,
    private readonly oauth: OAuthService,
    private readonly audit: AuditService,
  ) {}

  async discover(email: string): Promise<{ connectionId: string; protocol: string } | null> {
    const domain = email.split('@')[1]?.toLowerCase();
    if (domain === undefined) return null;
    const connection = await this.organizations.connectionForDomain(domain);
    return connection === undefined
      ? null
      : { connectionId: connection.id, protocol: connection.protocol };
  }

  private samlUrls(connectionId: string) {
    return {
      entityId: new URL(`/v1/auth/sso/${connectionId}/saml/metadata`, this.config.PUBLIC_URL).href,
      acs: new URL(`/v1/auth/sso/${connectionId}/saml/acs`, this.config.PUBLIC_URL).href,
    };
  }

  private oidcRedirectUri(connectionId: string): string {
    return new URL(`/v1/auth/sso/${connectionId}/oidc/callback`, this.config.PUBLIC_URL).href;
  }

  private saml(connectionId: string, settings: Extract<ConnectionSettings, { protocol: 'saml' }>) {
    const urls = this.samlUrls(connectionId);
    return new SAML({
      entryPoint: settings.entryPoint,
      idpIssuer: settings.idpIssuer,
      idpCert: settings.idpCert,
      issuer: urls.entityId,
      callbackUrl: urls.acs,
      audience: urls.entityId,
      wantAssertionsSigned: true,
      wantAuthnResponseSigned: false,
      validateInResponseTo: ValidateInResponseTo.always,
      requestIdExpirationPeriodMs: STATE_TTL_SECONDS * 1000,
      cacheProvider: new RedisSamlCache(this.redis, STATE_TTL_SECONDS),
      acceptedClockSkewMs: 60_000,
      identifierFormat: 'urn:oasis:names:tc:SAML:2.0:nameid-format:persistent',
      signatureAlgorithm: 'sha256',
    });
  }

  private oidc(connectionId: string, settings: Extract<ConnectionSettings, { protocol: 'oidc' }>) {
    const cacheKey = `${connectionId}:${settings.issuer}:${settings.clientId}`;
    let configuration = this.oidcConfigurations.get(cacheKey);
    if (configuration === undefined) {
      configuration = client
        .discovery(
          new URL(settings.issuer),
          settings.clientId,
          undefined,
          client.ClientSecretPost(settings.clientSecret),
          this.config.OAUTH_ALLOW_INSECURE_ISSUERS
            ? { execute: [client.allowInsecureRequests] }
            : undefined,
        )
        .catch((error: unknown) => {
          this.oidcConfigurations.delete(cacheKey);
          throw error;
        });
      this.oidcConfigurations.set(cacheKey, configuration);
    }
    return configuration;
  }

  async start(connectionId: string): Promise<URL> {
    const connection = await this.organizations.activeConnection(connectionId);
    const { settings } = connection;
    if (settings.protocol === 'saml') {
      return new URL(
        await this.saml(connection.id, settings).getAuthorizeUrlAsync('', undefined, {}),
      );
    }
    const state = client.randomState();
    const pending: PendingOidc = {
      connectionId,
      codeVerifier: client.randomPKCECodeVerifier(),
      nonce: client.randomNonce(),
    };
    await this.redis.set(stateKey(state), JSON.stringify(pending), 'EX', STATE_TTL_SECONDS);
    return client.buildAuthorizationUrl(await this.oidc(connection.id, settings), {
      redirect_uri: this.oidcRedirectUri(connectionId),
      scope: 'openid email profile',
      response_type: 'code',
      code_challenge: await client.calculatePKCECodeChallenge(pending.codeVerifier),
      code_challenge_method: 'S256',
      state,
      nonce: pending.nonce,
    });
  }

  async oidcCallback(
    connectionId: string,
    parameters: Record<string, string>,
    context: RequestContext,
  ): Promise<URL> {
    return this.oauth.handoff(async () => {
      const connection = await this.organizations.activeConnection(connectionId);
      if (connection.settings.protocol !== 'oidc') throw ssoFailed();
      const state = parameters.state ?? '';
      const raw = await this.redis.getdel(stateKey(state));
      if (raw === null) throw ssoFailed();
      const pending = JSON.parse(raw) as PendingOidc;
      if (pending.connectionId !== connectionId) throw ssoFailed();
      const callbackUrl = new URL(this.oidcRedirectUri(connectionId));
      for (const [name, value] of Object.entries(parameters)) {
        callbackUrl.searchParams.set(name, value);
      }
      let identity: SsoIdentity;
      try {
        const tokens = await client.authorizationCodeGrant(
          await this.oidc(connection.id, connection.settings),
          callbackUrl,
          {
            pkceCodeVerifier: pending.codeVerifier,
            expectedState: state,
            expectedNonce: pending.nonce,
            idTokenExpected: true,
          },
        );
        const claims = tokens.claims();
        if (claims === undefined) throw ssoFailed();
        identity = {
          subject: claims.sub,
          email: text(claims.email),
          displayName: text(claims.name),
        };
      } catch (error) {
        await this.audit.record('login.failed', null, context, { reason: 'sso', connectionId });
        throw error instanceof DomainError ? error : ssoFailed();
      }
      return this.resolveUser(connection, identity, context);
    });
  }

  async samlAssertion(
    connectionId: string,
    samlResponse: string,
    context: RequestContext,
  ): Promise<URL> {
    return this.oauth.handoff(async () => {
      const connection = await this.organizations.activeConnection(connectionId);
      if (connection.settings.protocol !== 'saml') throw ssoFailed();
      let identity: SsoIdentity;
      try {
        const { profile } = await this.saml(
          connection.id,
          connection.settings,
        ).validatePostResponseAsync({ SAMLResponse: samlResponse });
        if (profile === null) throw ssoFailed();
        const attributes = profile as Record<string, unknown>;
        identity = {
          subject: profile.nameID,
          email:
            text(profile.email) ??
            text(attributes.mail) ??
            text(attributes['http://schemas.xmlsoap.org/ws/2005/05/identity/claims/emailaddress']),
          displayName:
            text(attributes.displayName) ??
            text(attributes['http://schemas.microsoft.com/identity/claims/displayname']),
        };
      } catch (error) {
        await this.audit.record('login.failed', null, context, { reason: 'sso', connectionId });
        throw error instanceof DomainError ? error : ssoFailed();
      }
      return this.resolveUser(connection, identity, context);
    });
  }

  async samlMetadata(connectionId: string): Promise<string> {
    const connection = await this.organizations.activeConnection(connectionId);
    if (connection.settings.protocol !== 'saml') throw ssoFailed();
    return this.saml(connection.id, connection.settings).generateServiceProviderMetadata(
      null,
      null,
    );
  }

  private async resolveUser(
    connection: { id: string; organizationId: string; domain: string },
    identity: SsoIdentity,
    context: RequestContext,
  ): Promise<string> {
    const email = identity.email?.toLowerCase();
    if (email?.endsWith(`@${connection.domain.toLowerCase()}`) !== true) {
      await this.audit.record('login.failed', null, context, {
        reason: 'sso_domain_mismatch',
        connectionId: connection.id,
      });
      throw new DomainError(
        'sso_domain_mismatch',
        403,
        'Forbidden',
        'Adres z logowania firmowego nie należy do domeny organizacji',
      );
    }
    const provider = `sso:${connection.id}`;
    const [identityRow] = await this.db
      .select({ userId: userIdentities.userId })
      .from(userIdentities)
      .where(
        and(eq(userIdentities.provider, provider), eq(userIdentities.subject, identity.subject)),
      );
    let userId = identityRow?.userId;
    if (userId === undefined) {
      // Potwierdzona domena organizacji jest dowodem własności adresu — konto z tym adresem jest wiązane.
      const [existing] = await this.db
        .select({ id: users.id })
        .from(users)
        .where(eq(users.email, email));
      userId = existing?.id ?? (await this.provision(email, identity.displayName ?? email));
      if (existing === undefined) {
        await this.audit.record('account.registered', userId, context, {
          connectionId: connection.id,
        });
      }
      await this.db.insert(userIdentities).values({
        id: newId(),
        userId,
        provider,
        subject: identity.subject,
        email,
      });
      await this.audit.record('sso.linked', userId, context, { connectionId: connection.id });
    }
    await this.organizations.ensureMember(connection.organizationId, userId);
    return userId;
  }

  private async provision(email: string, displayName: string): Promise<string> {
    const userId = newId();
    await this.db.transaction(async (tx) => {
      await tx.insert(users).values({
        id: userId,
        email,
        emailVerifiedAt: new Date(),
        passwordHash: null,
        displayName: displayName.slice(0, 80),
        homeRegion: this.config.NEXUS_REGION,
      });
      await tx.insert(subscriptions).values({ userId, plan: 'business' });
    });
    return userId;
  }
}
