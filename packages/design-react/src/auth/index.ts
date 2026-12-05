// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/auth/index.ts
// Responsibility:   Implements index.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
export { PASSWORD_MIN_LENGTH, TOTP_LENGTH, type AuthFormStatus } from "./types.ts";
export {
  assertionToJson,
  base64UrlToBuffer,
  bufferToBase64Url,
  requestOptionsFromJson,
  type PasskeyAssertionJson,
  type PasskeyCredentialDescriptorJson,
  type PasskeyRequestOptionsJson,
} from "./passkey-codec.ts";
export {
  PasskeyButton,
  type PasskeyButtonProps,
  type PasskeyError,
  type PasskeyHandlers,
} from "./passkey-button.tsx";
export { SignInForm, type SignInFormProps, type SignInValues } from "./sign-in-form.tsx";
export { MfaChallenge, type MfaChallengeProps, type MfaMethod } from "./mfa-challenge.tsx";
export { TotpEnrollment, type TotpEnrollmentProps } from "./totp-enrollment.tsx";
export { RecoveryCodesList, type RecoveryCodesListProps } from "./recovery-codes-list.tsx";
export {
  RegistrationForm,
  type RegistrationFormProps,
  type RegistrationValues,
} from "./registration-form.tsx";
export { PasswordResetForm, type PasswordResetFormProps } from "./password-reset-form.tsx";
export {
  NewPasswordForm,
  type NewPasswordFormProps,
  type NewPasswordValues,
} from "./new-password-form.tsx";
export {
  ExternalProviderButtons,
  type ExternalProvider,
  type ExternalProviderButtonsProps,
} from "./external-provider-buttons.tsx";

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
