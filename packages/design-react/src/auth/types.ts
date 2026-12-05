// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/auth/types.ts
// Responsibility:   Implements types.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
export type AuthFormStatus = "idle" | "submitting";

/** Stała określa minimalną długość hasła z polityki `identity.md`. */
export const PASSWORD_MIN_LENGTH = 12;

/** Stała określa liczbę cyfr kodu z aplikacji uwierzytelniającej. */
export const TOTP_LENGTH = 6;

const EMAIL_SHAPE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

/** Komunikat błędu adresu e-mail albo `undefined`, gdy adres ma poprawny kształt. */
export function emailError(value: string): string | undefined {
  const email = value.trim();
  if (email === "") return "Podaj adres e-mail.";
  return EMAIL_SHAPE.test(email) ? undefined : "Podaj adres e-mail w formacie nazwa@domena.pl.";
}

/** Komunikat błędu nowego hasła albo `undefined`, gdy hasło spełnia politykę długości. */
export function newPasswordError(value: string): string | undefined {
  if (value === "") return "Podaj hasło.";
  return value.length >= PASSWORD_MIN_LENGTH
    ? undefined
    : `Hasło musi mieć co najmniej ${String(PASSWORD_MIN_LENGTH)} znaków.`;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
