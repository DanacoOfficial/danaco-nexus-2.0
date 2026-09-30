import { Inject, Injectable } from '@nestjs/common';
import { and, count, eq, ne } from 'drizzle-orm';
import { DATABASE, type Database } from '../database/database.module.js';
import { passkeys, subscriptions, users } from '../database/schema.js';
import { DomainError } from '../common/problem.js';
import { TotpService } from '../auth/totp.service.js';
import { DELETION_GRACE_DAYS } from '../privacy/privacy.service.js';

@Injectable()
export class ProfileService {
  constructor(
    @Inject(DATABASE) private readonly db: Database,
    private readonly totp: TotpService,
  ) {}

  async get(userId: string) {
    const [row] = await this.db
      .select({ user: users, plan: subscriptions.plan })
      .from(users)
      .leftJoin(subscriptions, eq(subscriptions.userId, users.id))
      .where(eq(users.id, userId));
    if (row === undefined)
      throw new DomainError('user_not_found', 404, 'Not Found', 'Konto nie istnieje');
    const [passkeyCount] = await this.db
      .select({ value: count() })
      .from(passkeys)
      .where(eq(passkeys.userId, userId));
    const { user } = row;
    return {
      id: user.id,
      email: user.email,
      emailVerified: user.emailVerifiedAt !== null,
      username: user.username,
      displayName: user.displayName,
      hasAvatar: user.avatarKey !== null,
      locale: user.locale as 'pl' | 'en',
      homeRegion: user.homeRegion,
      plan: row.plan ?? 'free',
      hasPassword: user.passwordHash !== null,
      mfa: { totp: await this.totp.isEnabled(userId), passkeys: Number(passkeyCount?.value ?? 0) },
      deletionScheduledAt:
        user.deletionRequestedAt === null
          ? null
          : new Date(
              user.deletionRequestedAt.getTime() + DELETION_GRACE_DAYS * 24 * 3600 * 1000,
            ).toISOString(),
      createdAt: user.createdAt.toISOString(),
    };
  }

  async update(
    userId: string,
    changes: {
      displayName?: string | undefined;
      username?: string | undefined;
      locale?: 'pl' | 'en' | undefined;
    },
  ) {
    if (changes.username !== undefined) {
      const [taken] = await this.db
        .select({ id: users.id })
        .from(users)
        .where(and(eq(users.username, changes.username), ne(users.id, userId)));
      if (taken)
        throw new DomainError('username_taken', 409, 'Conflict', 'Nazwa użytkownika jest zajęta');
    }
    const set = Object.fromEntries(
      Object.entries(changes).filter(([, value]) => value !== undefined),
    );
    await this.db
      .update(users)
      .set({ ...set, updatedAt: new Date() })
      .where(eq(users.id, userId));
    return this.get(userId);
  }
}
