import { z } from 'zod';
import type { AuthenticationResponseJSON, RegistrationResponseJSON } from '@simplewebauthn/server';
import { deviceSchema } from './schemas.js';

const base64url = z
  .string()
  .regex(/^[A-Za-z0-9_-]+$/)
  .max(4096);
const transports = z
  .array(z.enum(['ble', 'cable', 'hybrid', 'internal', 'nfc', 'smart-card', 'usb']))
  .optional();

/** Odpowiedź `navigator.credentials.create()` w postaci JSON (WebAuthn Level 3 `toJSON()`). */
export const registrationResponse = z.looseObject({
  id: base64url,
  rawId: base64url,
  type: z.literal('public-key'),
  response: z.looseObject({
    clientDataJSON: base64url,
    attestationObject: base64url,
    transports,
  }),
  clientExtensionResults: z.record(z.string(), z.unknown()).default({}),
  authenticatorAttachment: z.enum(['platform', 'cross-platform']).optional(),
}) as unknown as z.ZodType<RegistrationResponseJSON>;

/** Odpowiedź `navigator.credentials.get()` w postaci JSON. */
export const authenticationResponse = z.looseObject({
  id: base64url,
  rawId: base64url,
  type: z.literal('public-key'),
  response: z.looseObject({
    clientDataJSON: base64url,
    authenticatorData: base64url,
    signature: base64url,
    userHandle: base64url.optional(),
  }),
  clientExtensionResults: z.record(z.string(), z.unknown()).default({}),
  authenticatorAttachment: z.enum(['platform', 'cross-platform']).optional(),
}) as unknown as z.ZodType<AuthenticationResponseJSON>;

/** Opcje ceremonii przekazywane do przeglądarki bez zmian (`PublicKeyCredential.parse*OptionsFromJSON`). */
export const webauthnOptions = z.record(z.string(), z.unknown());

export const registerPasskeyRequest = z.object({
  name: z.string().trim().min(1).max(64),
  response: registrationResponse,
});
export const renamePasskeyRequest = z.object({ name: z.string().trim().min(1).max(64) });
export const passkeyItem = z.object({
  id: z.uuid(),
  name: z.string(),
  backupEligible: z.boolean(),
  backupState: z.boolean(),
  createdAt: z.iso.datetime(),
  lastUsedAt: z.iso.datetime().nullable(),
});
export const passkeysResponse = z.object({ items: z.array(passkeyItem) });

export const passkeyLoginOptionsResponse = z.object({
  ceremonyId: z.string(),
  options: webauthnOptions,
});
export const passkeyLoginRequest = z.object({
  ceremonyId: z.string().min(10).max(100),
  response: authenticationResponse,
  device: deviceSchema,
});
export const mfaChallengeRequest = z.object({ challengeId: z.string().min(10).max(100) });
export const mfaPasskeyRequest = z.object({
  challengeId: z.string().min(10).max(100),
  response: authenticationResponse,
});
