import * as client from 'openid-client';
import { SignJWT, importPKCS8 } from 'jose';
import type { AppConfig } from '../config/config.js';
import { DomainError } from '../common/problem.js';

export const OAUTH_PROVIDER_IDS = ['google', 'microsoft', 'apple', 'github'] as const;
export type OAuthProviderId = (typeof OAUTH_PROVIDER_IDS)[number];

/** Tożsamość zwrócona przez dostawcę po udanym logowaniu. */
export interface ExternalProfile {
  readonly subject: string;
  readonly email: string | undefined;
  /** Adres potwierdzony przez dostawcę — tylko taki łączy się z istniejącym kontem Nexus. */
  readonly emailVerified: boolean;
  readonly displayName: string | undefined;
}

export interface AuthorizationChecks {
  readonly codeVerifier: string;
  readonly state: string;
  readonly nonce: string;
}

export interface OAuthProvider {
  readonly id: OAuthProviderId;
  authorizationUrl(redirectUri: string, checks: AuthorizationChecks): Promise<URL>;
  complete(callbackUrl: URL, checks: AuthorizationChecks): Promise<ExternalProfile>;
}

export const oauthFailed = () =>
  new DomainError('oauth_failed', 401, 'Unauthorized', 'Logowanie u dostawcy nie powiodło się');

const stringClaim = (value: unknown): string | undefined =>
  typeof value === 'string' && value.length > 0 ? value : undefined;

/** Dostawca OpenID Connect z discovery; metadane pobierane raz i buforowane w procesie. */
class OidcProvider implements OAuthProvider {
  private configuration: Promise<client.Configuration> | undefined;

  constructor(
    readonly id: OAuthProviderId,
    private readonly issuer: string,
    private readonly clientId: string,
    private readonly authentication: () => Promise<client.ClientAuth>,
    private readonly allowInsecure: boolean,
    private readonly extraParameters: Record<string, string> = {},
  ) {}

  private async server(): Promise<client.Configuration> {
    this.configuration ??= client
      .discovery(
        new URL(this.issuer),
        this.clientId,
        undefined,
        undefined,
        this.allowInsecure ? { execute: [client.allowInsecureRequests] } : undefined,
      )
      .catch((error: unknown) => {
        this.configuration = undefined;
        throw error;
      });
    return this.configuration;
  }

  /** Konfiguracja z aktualnym uwierzytelnieniem klienta (Apple: sekret JWT ważny krótko). */
  private async withClientAuth(): Promise<client.Configuration> {
    const server = await this.server();
    const configuration = new client.Configuration(
      server.serverMetadata(),
      this.clientId,
      undefined,
      await this.authentication(),
    );
    if (this.allowInsecure) client.allowInsecureRequests(configuration);
    return configuration;
  }

  async authorizationUrl(redirectUri: string, checks: AuthorizationChecks): Promise<URL> {
    return client.buildAuthorizationUrl(await this.server(), {
      redirect_uri: redirectUri,
      scope: 'openid email profile',
      response_type: 'code',
      code_challenge: await client.calculatePKCECodeChallenge(checks.codeVerifier),
      code_challenge_method: 'S256',
      state: checks.state,
      nonce: checks.nonce,
      ...this.extraParameters,
    });
  }

  async complete(callbackUrl: URL, checks: AuthorizationChecks): Promise<ExternalProfile> {
    const tokens = await client.authorizationCodeGrant(await this.withClientAuth(), callbackUrl, {
      pkceCodeVerifier: checks.codeVerifier,
      expectedState: checks.state,
      expectedNonce: checks.nonce,
      idTokenExpected: true,
    });
    const claims = tokens.claims();
    if (claims === undefined) throw oauthFailed();
    const name =
      stringClaim(claims.name) ??
      [stringClaim(claims.given_name), stringClaim(claims.family_name)].filter(Boolean).join(' ');
    return {
      subject: claims.sub,
      email: stringClaim(claims.email)?.toLowerCase(),
      // Apple zwraca `email_verified` jako tekst "true".
      emailVerified: claims.email_verified === true || claims.email_verified === 'true',
      displayName: name.length > 0 ? name : undefined,
    };
  }
}

interface GithubEmail {
  email: string;
  primary: boolean;
  verified: boolean;
}

/** GitHub nie jest dostawcą OIDC: OAuth 2.0 z PKCE, profil i adresy z REST API. */
class GithubProvider implements OAuthProvider {
  readonly id = 'github';
  private readonly configuration: client.Configuration;

  constructor(
    webUrl: string,
    private readonly apiUrl: string,
    clientId: string,
    clientSecret: string,
    allowInsecure: boolean,
  ) {
    this.configuration = new client.Configuration(
      {
        issuer: webUrl,
        authorization_endpoint: new URL('/login/oauth/authorize', webUrl).href,
        token_endpoint: new URL('/login/oauth/access_token', webUrl).href,
      },
      clientId,
      undefined,
      client.ClientSecretPost(clientSecret),
    );
    if (allowInsecure) client.allowInsecureRequests(this.configuration);
  }

  authorizationUrl(redirectUri: string, checks: AuthorizationChecks): Promise<URL> {
    return client.calculatePKCECodeChallenge(checks.codeVerifier).then((challenge) =>
      client.buildAuthorizationUrl(this.configuration, {
        redirect_uri: redirectUri,
        scope: 'read:user user:email',
        code_challenge: challenge,
        code_challenge_method: 'S256',
        state: checks.state,
      }),
    );
  }

  private async api<T>(accessToken: string, path: string): Promise<T> {
    const response = await fetch(new URL(path, this.apiUrl), {
      headers: {
        authorization: `Bearer ${accessToken}`,
        accept: 'application/vnd.github+json',
        'user-agent': 'nexus-account',
      },
      signal: AbortSignal.timeout(5000),
    });
    if (!response.ok) throw oauthFailed();
    return (await response.json()) as T;
  }

  async complete(callbackUrl: URL, checks: AuthorizationChecks): Promise<ExternalProfile> {
    const tokens = await client.authorizationCodeGrant(this.configuration, callbackUrl, {
      pkceCodeVerifier: checks.codeVerifier,
      expectedState: checks.state,
    });
    const user = await this.api<{ id: number; name: string | null; login: string }>(
      tokens.access_token,
      '/user',
    );
    const emails = await this.api<GithubEmail[]>(tokens.access_token, '/user/emails');
    const primary = emails.find((entry) => entry.primary);
    return {
      subject: String(user.id),
      email: primary?.email.toLowerCase(),
      emailVerified: primary?.verified === true,
      displayName: user.name ?? user.login,
    };
  }
}

/** Sekret klienta Apple: JWT ES256 podpisany kluczem zespołu, ważny 5 minut (limit Apple: 6 miesięcy). */
export async function appleClientSecret(apple: {
  clientId: string;
  teamId: string;
  keyId: string;
  privateKey: string;
}): Promise<string> {
  const key = await importPKCS8(apple.privateKey, 'ES256');
  return new SignJWT({})
    .setProtectedHeader({ alg: 'ES256', kid: apple.keyId })
    .setIssuer(apple.teamId)
    .setSubject(apple.clientId)
    .setAudience('https://appleid.apple.com')
    .setIssuedAt()
    .setExpirationTime('5m')
    .sign(key);
}

/** Dostawcy włączeni konfiguracją; brak zmiennych dostawcy = dostawca niedostępny (BLOCKERS.md B6). */
export function createOAuthProviders(config: AppConfig): Map<OAuthProviderId, OAuthProvider> {
  const insecure = config.OAUTH_ALLOW_INSECURE_ISSUERS;
  const providers = new Map<OAuthProviderId, OAuthProvider>();
  const secretPost = (secret: string) => () => Promise.resolve(client.ClientSecretPost(secret));
  if (config.OAUTH_GOOGLE_CLIENT_ID && config.OAUTH_GOOGLE_CLIENT_SECRET) {
    providers.set(
      'google',
      new OidcProvider(
        'google',
        config.OAUTH_GOOGLE_ISSUER,
        config.OAUTH_GOOGLE_CLIENT_ID,
        secretPost(config.OAUTH_GOOGLE_CLIENT_SECRET),
        insecure,
      ),
    );
  }
  if (config.OAUTH_MICROSOFT_CLIENT_ID && config.OAUTH_MICROSOFT_CLIENT_SECRET) {
    providers.set(
      'microsoft',
      new OidcProvider(
        'microsoft',
        config.OAUTH_MICROSOFT_ISSUER,
        config.OAUTH_MICROSOFT_CLIENT_ID,
        secretPost(config.OAUTH_MICROSOFT_CLIENT_SECRET),
        insecure,
      ),
    );
  }
  if (
    config.OAUTH_APPLE_CLIENT_ID &&
    config.OAUTH_APPLE_TEAM_ID &&
    config.OAUTH_APPLE_KEY_ID &&
    config.OAUTH_APPLE_PRIVATE_KEY
  ) {
    const apple = {
      clientId: config.OAUTH_APPLE_CLIENT_ID,
      teamId: config.OAUTH_APPLE_TEAM_ID,
      keyId: config.OAUTH_APPLE_KEY_ID,
      privateKey: config.OAUTH_APPLE_PRIVATE_KEY,
    };
    providers.set(
      'apple',
      new OidcProvider(
        'apple',
        config.OAUTH_APPLE_ISSUER,
        apple.clientId,
        async () => client.ClientSecretPost(await appleClientSecret(apple)),
        insecure,
        // Apple zwraca adres i imię tylko przy response_mode=form_post.
        { response_mode: 'form_post' },
      ),
    );
  }
  if (config.OAUTH_GITHUB_CLIENT_ID && config.OAUTH_GITHUB_CLIENT_SECRET) {
    providers.set(
      'github',
      new GithubProvider(
        config.OAUTH_GITHUB_WEB_URL,
        config.OAUTH_GITHUB_API_URL,
        config.OAUTH_GITHUB_CLIENT_ID,
        config.OAUTH_GITHUB_CLIENT_SECRET,
        insecure,
      ),
    );
  }
  return providers;
}
