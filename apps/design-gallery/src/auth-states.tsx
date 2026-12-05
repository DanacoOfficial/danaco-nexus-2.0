// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-gallery/src/auth-states.tsx
// Responsibility:   Implements auth-states.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useState, type ReactElement } from "react";
import {
  ExternalProviderButtons,
  MfaChallenge,
  NewPasswordForm,
  PasswordResetForm,
  RecoveryCodesList,
  RegistrationForm,
  SignInForm,
  TotpEnrollment,
  type PasskeyHandlers,
  type PasskeyRequestOptionsJson,
} from "@nexus/design-react/auth";

export interface AuthState {
  id: string;
  title: string;
  /** Pole oznacza stan wymagający przeglądarki bez `window.PublicKeyCredential`. */
  withoutWebAuthn?: boolean;
  render: (report: (event: string) => void) => ReactElement;
}

const noop = () => undefined;
const QR_CODE =
  "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 21 21'%3E%3Cpath fill='black' d='M0 0h7v7H0zM14 0h7v7h-7zM0 14h7v7H0zM9 0h2v2H9zM9 4h4v2H9zM8 9h5v2H8zM14 9h2v5h-2zM18 10h3v2h-3zM9 14h4v2H9zM15 16h6v2h-6zM9 18h2v3H9zM13 19h3v2h-3z'/%3E%3C/svg%3E";
const SECRET = "JBSWY3DPEHPK3PXP";
const CODES = [
  "k7f2-9xqa",
  "m3p8-2vtw",
  "c6d1-7hzn",
  "b9r4-5jle",
  "x2w7-1ksu",
  "t8n3-6gpy",
  "q5h9-4dvc",
  "e1z6-8fmb",
  "y4j2-3rax",
  "a7u5-9ltk",
];

function randomChallenge(): string {
  const bytes = crypto.getRandomValues(new Uint8Array(32));
  return btoa(String.fromCharCode(...bytes))
    .replace(/\+/g, "-")
    .replace(/\//g, "_")
    .replace(/=+$/, "");
}

function passkeyHandlers(report: (event: string) => void): PasskeyHandlers {
  return {
    getOptions: (): Promise<PasskeyRequestOptionsJson> =>
      Promise.resolve({
        challenge: randomChallenge(),
        rpId: location.hostname,
        userVerification: "required",
      }),
    onAssertion: () => {
      report("passkey-success");
    },
    onError: ({ reason }) => {
      report(`passkey-${reason}`);
    },
  };
}

const providers = (
  <ExternalProviderButtons
    providers={["google", "microsoft", "apple", "github"]}
    hrefFor={(provider) => `#${provider}`}
  />
);

function SubmittingSignIn() {
  const [status, setStatus] = useState<"idle" | "submitting">("idle");
  return (
    <SignInForm
      headingLevel={2}
      status={status}
      forgotPasswordHref="#odzyskiwanie"
      registerHref="#rejestracja"
      initialEmail="anna.kowalska@example.pl"
      onSubmit={() => {
        setStatus("submitting");
      }}
    />
  );
}

export const AUTH_STATES: readonly AuthState[] = [
  {
    id: "sign-in-empty",
    title: "Logowanie: pusty formularz",
    render: () => (
      <SignInForm
        headingLevel={2}
        forgotPasswordHref="#odzyskiwanie"
        registerHref="#rejestracja"
        providers={providers}
        passkey={passkeyHandlers(noop)}
        onSubmit={noop}
      />
    ),
  },
  {
    id: "sign-in-error",
    title: "Logowanie: błąd",
    render: () => (
      <SignInForm
        headingLevel={2}
        forgotPasswordHref="#odzyskiwanie"
        registerHref="#rejestracja"
        initialEmail="anna.kowalska@example.pl"
        error="Nieprawidłowy adres e-mail lub hasło."
        onSubmit={noop}
      />
    ),
  },
  {
    id: "sign-in-submitting",
    title: "Logowanie: wysyłanie",
    render: () => <SubmittingSignIn />,
  },
  {
    id: "sign-in-passkey",
    title: "Logowanie kluczem dostępu",
    render: (report) => (
      <SignInForm
        headingLevel={2}
        forgotPasswordHref="#odzyskiwanie"
        passkey={passkeyHandlers(report)}
        onSubmit={noop}
      />
    ),
  },
  {
    id: "sign-in-no-webauthn",
    title: "Logowanie: przeglądarka bez WebAuthn",
    withoutWebAuthn: true,
    render: () => (
      <SignInForm
        headingLevel={2}
        forgotPasswordHref="#odzyskiwanie"
        registerHref="#rejestracja"
        passkey={passkeyHandlers(noop)}
        onSubmit={noop}
      />
    ),
  },
  {
    id: "mfa-totp",
    title: "Drugi składnik: kod z aplikacji",
    render: () => (
      <MfaChallenge
        headingLevel={2}
        methods={["totp", "recovery_code", "passkey"]}
        passkey={passkeyHandlers(noop)}
        onSubmitTotp={noop}
        onSubmitRecoveryCode={noop}
      />
    ),
  },
  {
    id: "mfa-error",
    title: "Drugi składnik: błędny kod",
    render: () => (
      <MfaChallenge
        headingLevel={2}
        methods={["totp", "recovery_code"]}
        error="Kod jest nieprawidłowy lub wygasł. Spróbuj ponownie."
        onSubmitTotp={noop}
        onSubmitRecoveryCode={noop}
      />
    ),
  },
  {
    id: "mfa-submitting",
    title: "Drugi składnik: wysyłanie",
    render: () => (
      <MfaChallenge
        headingLevel={2}
        methods={["totp"]}
        status="submitting"
        onSubmitTotp={noop}
        onSubmitRecoveryCode={noop}
      />
    ),
  },
  {
    id: "mfa-passkey",
    title: "Drugi składnik: klucz dostępu",
    render: (report) => (
      <MfaChallenge
        headingLevel={2}
        methods={["passkey"]}
        passkey={passkeyHandlers(report)}
        onSubmitTotp={noop}
        onSubmitRecoveryCode={noop}
      />
    ),
  },
  {
    id: "totp-enrollment",
    title: "Konfiguracja aplikacji uwierzytelniającej",
    render: () => (
      <TotpEnrollment headingLevel={2} qrCodeSrc={QR_CODE} secret={SECRET} onConfirm={noop} />
    ),
  },
  {
    id: "recovery-codes",
    title: "Kody zapasowe",
    render: () => (
      <RecoveryCodesList headingLevel={2} codes={CODES} onDownload={noop} onConfirm={noop} />
    ),
  },
  {
    id: "registration-empty",
    title: "Rejestracja: pusty formularz",
    render: () => (
      <RegistrationForm
        headingLevel={2}
        termsHref="#regulamin"
        signInHref="#zaloguj"
        providers={providers}
        onSubmit={noop}
      />
    ),
  },
  {
    id: "registration-error",
    title: "Rejestracja: błąd",
    render: () => (
      <RegistrationForm
        headingLevel={2}
        termsHref="#regulamin"
        signInHref="#zaloguj"
        error="Nie udało się założyć konta. Spróbuj ponownie za chwilę."
        fieldErrors={{ email: "Ten adres nie może zostać użyty do rejestracji." }}
        onSubmit={noop}
      />
    ),
  },
  {
    id: "password-reset-empty",
    title: "Odzyskiwanie hasła: pusty formularz",
    render: () => <PasswordResetForm headingLevel={2} signInHref="#zaloguj" onSubmit={noop} />,
  },
  {
    id: "password-reset-sent",
    title: "Odzyskiwanie hasła: wiadomość wysłana",
    render: () => (
      <PasswordResetForm headingLevel={2} signInHref="#zaloguj" status="sent" onSubmit={noop} />
    ),
  },
  {
    id: "new-password-empty",
    title: "Nowe hasło: pusty formularz",
    render: () => <NewPasswordForm headingLevel={2} onSubmit={noop} />,
  },
  {
    id: "new-password-error",
    title: "Nowe hasło: błąd",
    render: () => (
      <NewPasswordForm
        headingLevel={2}
        error="Odnośnik wygasł. Poproś o nowy na ekranie odzyskiwania hasła."
        onSubmit={noop}
      />
    ),
  },
];

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
