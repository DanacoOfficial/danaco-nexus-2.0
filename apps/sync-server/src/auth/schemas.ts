import { z } from 'zod';
import { passwordSchema } from './password.js';

export const deviceSchema = z.object({
  name: z.string().trim().min(1).max(120),
  platform: z.enum(['windows', 'macos', 'linux', 'android', 'ios', 'web']),
  clientVersion: z.string().max(40).optional(),
});

export const registerRequest = z.object({
  email: z.email().max(254),
  password: passwordSchema,
  displayName: z.string().trim().min(1).max(80),
  username: z
    .string()
    .regex(
      /^[a-z0-9](?:[a-z0-9._-]{1,30}[a-z0-9])$/,
      'małe litery, cyfry, kropka, podkreślnik, myślnik; 3–32 znaki',
    )
    .optional(),
  locale: z.enum(['pl', 'en']).default('pl'),
});

export const loginRequest = z.object({
  /** Adres e-mail albo nazwa użytkownika. */
  identifier: z.string().trim().min(3).max(254),
  password: z.string().min(1).max(128),
  device: deviceSchema,
});

export const tokenResponse = z.object({
  accessToken: z.string(),
  /** Pomijany dla portalu — tam refresh token jest w ciasteczku HttpOnly. */
  refreshToken: z.string().optional(),
  expiresIn: z.number().int(),
  tokenType: z.literal('Bearer'),
  sessionId: z.uuid(),
});

export const loginResponse = z.discriminatedUnion('mfaRequired', [
  z.object({ mfaRequired: z.literal(false), tokens: tokenResponse }),
  z.object({
    mfaRequired: z.literal(true),
    challengeId: z.string(),
    methods: z.array(z.enum(['totp', 'passkey', 'recovery'])),
  }),
]);

export const mfaCodeRequest = z.object({
  challengeId: z.string().min(10).max(100),
  code: z.string().min(6).max(20),
});
export const refreshRequest = z.object({ refreshToken: z.string().min(20).max(200).optional() });
export const emailRequest = z.object({ email: z.email().max(254) });
export const tokenRequest = z.object({ token: z.string().min(20).max(200) });
export const resetPasswordRequest = z.object({
  token: z.string().min(20).max(200),
  password: passwordSchema,
});
export const changePasswordRequest = z.object({
  currentPassword: z.string().min(1).max(128),
  newPassword: passwordSchema,
});
export const acceptedResponse = z.object({ status: z.literal('accepted') });
export type TokenResponse = z.infer<typeof tokenResponse>;
