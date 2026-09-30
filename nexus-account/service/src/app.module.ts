import { Module, type DynamicModule } from '@nestjs/common';
import type { Logger } from 'pino';
import { APP_CONFIG, type AppConfig } from './config/config.js';
import { FIELD_CIPHER, FieldCipher } from './common/crypto.js';
import { LOGGER } from './common/logger.js';
import { DatabaseModule } from './database/database.module.js';
import { RedisModule } from './redis/redis.module.js';
import { HealthController } from './health/health.controller.js';
import { AuditService } from './audit/audit.service.js';
import { RateLimiter } from './rate-limit/rate-limiter.js';
import { MAIL_TRANSPORT, MailService, createMailTransport } from './mail/mail.service.js';
import { PasswordService } from './auth/password.js';
import { MfaChallengeStore } from './auth/mfa-challenge.js';
import { TotpService } from './auth/totp.service.js';
import { AccountService } from './auth/account.service.js';
import { AuthController } from './auth/auth.controller.js';
import { PasskeyService } from './auth/passkey.service.js';
import { PasskeyAuthController, PasskeyManagementController } from './auth/passkey.controller.js';
import { SigningKeyService } from './tokens/signing-keys.service.js';
import { TokenService } from './tokens/token.service.js';
import { AuthGuard } from './tokens/auth.guard.js';
import { JwksController } from './tokens/jwks.controller.js';
import { SessionService } from './sessions/session.service.js';
import { ProfileService } from './me/profile.service.js';
import { MeController } from './me/me.controller.js';
import { AvatarService } from './me/avatar.service.js';
import { SyncService } from './sync/sync.service.js';
import { SyncController } from './sync/sync.controller.js';
import { BrowserCredentialsService } from './browser/browser-credentials.service.js';
import { BrowserCredentialsController } from './browser/browser-credentials.controller.js';
import { OAuthService, oauthProvidersFactory } from './oauth/oauth.service.js';
import { OAuthController } from './oauth/oauth.controller.js';
import { DnsTxtResolver, OrganizationsService } from './organizations/organizations.service.js';
import { SsoService } from './organizations/sso.service.js';
import { PrivacyService } from './privacy/privacy.service.js';
import { PrivacyController } from './privacy/privacy.controller.js';
import { BillingService } from './subscriptions/billing.service.js';
import { SubscriptionsController } from './subscriptions/subscriptions.controller.js';
import {
  OrganizationsController,
  SsoController,
} from './organizations/organizations.controller.js';
import { FamiliesService } from './families/families.service.js';
import { ProfilePolicyService } from './families/profile-policy.service.js';
import {
  FamiliesController,
  OrganizationPoliciesController,
  ProfilePolicyController,
} from './families/families.controller.js';

@Module({})
export class CoreModule {
  static forRoot(config: AppConfig, logger: Logger): DynamicModule {
    return {
      module: CoreModule,
      global: true,
      providers: [
        { provide: APP_CONFIG, useValue: config },
        { provide: LOGGER, useValue: logger },
        { provide: FIELD_CIPHER, useValue: new FieldCipher(config.NEXUS_DATA_ENCRYPTION_KEYS) },
      ],
      exports: [APP_CONFIG, LOGGER, FIELD_CIPHER],
    };
  }
}

@Module({})
export class AppModule {
  static forRoot(config: AppConfig, logger: Logger): DynamicModule {
    return {
      module: AppModule,
      imports: [CoreModule.forRoot(config, logger), DatabaseModule, RedisModule],
      controllers: [
        HealthController,
        JwksController,
        AuthController,
        PasskeyAuthController,
        MeController,
        PasskeyManagementController,
        OAuthController,
        OrganizationsController,
        SsoController,
        PrivacyController,
        SubscriptionsController,
        SyncController,
        BrowserCredentialsController,
        FamiliesController,
        OrganizationPoliciesController,
        ProfilePolicyController,
      ],
      providers: [
        { provide: MAIL_TRANSPORT, useFactory: () => createMailTransport(config) },
        AuditService,
        RateLimiter,
        MailService,
        PasswordService,
        MfaChallengeStore,
        TotpService,
        SigningKeyService,
        TokenService,
        AuthGuard,
        SessionService,
        AccountService,
        ProfileService,
        PasskeyService,
        oauthProvidersFactory,
        OAuthService,
        DnsTxtResolver,
        OrganizationsService,
        SsoService,
        PrivacyService,
        BillingService,
        AvatarService,
        SyncService,
        BrowserCredentialsService,
        FamiliesService,
        ProfilePolicyService,
      ],
    };
  }
}
