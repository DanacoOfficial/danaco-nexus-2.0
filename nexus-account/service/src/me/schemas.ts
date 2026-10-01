import { z } from 'zod';

export const profileResponse = z.object({
  id: z.uuid(),
  email: z.email(),
  emailVerified: z.boolean(),
  username: z.string().nullable(),
  displayName: z.string(),
  hasAvatar: z.boolean(),
  locale: z.enum(['pl', 'en']),
  homeRegion: z.string(),
  plan: z.enum(['free', 'plus', 'business']),
  hasPassword: z.boolean(),
  mfa: z.object({ totp: z.boolean(), passkeys: z.number().int() }),
  deletionScheduledAt: z.iso.datetime().nullable(),
  createdAt: z.iso.datetime(),
});

export const updateProfileRequest = z
  .object({
    displayName: z.string().trim().min(1).max(80).optional(),
    username: z
      .string()
      .regex(/^[a-z0-9](?:[a-z0-9._-]{1,30}[a-z0-9])$/)
      .optional(),
    locale: z.enum(['pl', 'en']).optional(),
  })
  .refine(
    (value) => Object.values(value).some((field) => field !== undefined),
    'Podaj co najmniej jedno pole',
  );

export const totpEnrollResponse = z.object({ secret: z.string(), otpauthUri: z.string() });
export const codeRequest = z.object({ code: z.string().regex(/^\d{6}$/) });
export const passwordConfirmRequest = z.object({ password: z.string().min(1).max(128) });
export const recoveryCodesResponse = z.object({ recoveryCodes: z.array(z.string()) });

export const sessionItem = z.object({
  id: z.uuid(),
  current: z.boolean(),
  authMethods: z.array(z.string()),
  ip: z.string().nullable(),
  userAgent: z.string().nullable(),
  createdAt: z.iso.datetime(),
  lastSeenAt: z.iso.datetime(),
  device: z
    .object({
      id: z.uuid(),
      name: z.string(),
      platform: z.string(),
      clientVersion: z.string().nullable(),
    })
    .nullable(),
});
export const sessionsResponse = z.object({ items: z.array(sessionItem) });
export const revokedResponse = z.object({ revoked: z.number().int() });
export const deviceItem = z.object({
  id: z.uuid(),
  name: z.string(),
  platform: z.string(),
  clientVersion: z.string().nullable(),
  lastSeenAt: z.iso.datetime(),
  createdAt: z.iso.datetime(),
});
export const devicesResponse = z.object({ items: z.array(deviceItem) });
export const renameDeviceRequest = z.object({ name: z.string().trim().min(1).max(120) });
export const securityEventsQuery = z.object({
  limit: z.coerce.number().int().min(1).max(100).default(50),
  before: z.iso.datetime().optional(),
});
export const securityEventsResponse = z.object({
  items: z.array(
    z.object({
      id: z.uuid(),
      type: z.string(),
      ip: z.string().nullable(),
      userAgent: z.string().nullable(),
      createdAt: z.iso.datetime(),
    }),
  ),
  nextBefore: z.iso.datetime().nullable(),
});
export const idParam = z.uuid();
