// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/tests/auth/autocomplete.test.tsx
// Responsibility:   Implements autocomplete.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// @vitest-environment happy-dom
import type { ReactElement } from "react";
import { describe, expect, it, vi } from "vitest";
import {
  MfaChallenge,
  NewPasswordForm,
  PasswordResetForm,
  RegistrationForm,
  SignInForm,
  TotpEnrollment,
} from "../../src/auth/index.ts";
import { click, mount, q, qa } from "../support/dom.tsx";
import { pasteInto } from "./support.tsx";

const noop = vi.fn();

const QR = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg'/%3E";

interface FieldCase {
  name: string;
  element: () => ReactElement;
  selector: string;
  autocomplete: string;
}

const CASES: readonly FieldCase[] = [
  {
    name: "SignInForm: adres",
    element: () => <SignInForm onSubmit={noop} forgotPasswordHref="/odzyskiwanie" />,
    selector: 'input[name="username"]',
    autocomplete: "username webauthn",
  },
  {
    name: "SignInForm: hasło",
    element: () => <SignInForm onSubmit={noop} forgotPasswordHref="/odzyskiwanie" />,
    selector: 'input[name="password"]',
    autocomplete: "current-password",
  },
  {
    name: "MfaChallenge: kod z aplikacji",
    element: () => (
      <MfaChallenge
        methods={["totp", "recovery_code"]}
        onSubmitTotp={noop}
        onSubmitRecoveryCode={noop}
      />
    ),
    selector: 'input[name="totp"]',
    autocomplete: "one-time-code",
  },
  {
    name: "TotpEnrollment: kod potwierdzenia",
    element: () => <TotpEnrollment qrCodeSrc={QR} secret="JBSWY3DPEHPK3PXP" onConfirm={noop} />,
    selector: 'input[name="totp"]',
    autocomplete: "one-time-code",
  },
  {
    name: "RegistrationForm: adres",
    element: () => <RegistrationForm termsHref="/regulamin" onSubmit={noop} />,
    selector: 'input[name="email"]',
    autocomplete: "email",
  },
  {
    name: "RegistrationForm: hasło",
    element: () => <RegistrationForm termsHref="/regulamin" onSubmit={noop} />,
    selector: 'input[name="new-password"]',
    autocomplete: "new-password",
  },
  {
    name: "RegistrationForm: imię i nazwisko",
    element: () => <RegistrationForm termsHref="/regulamin" withDisplayName onSubmit={noop} />,
    selector: 'input[name="name"]',
    autocomplete: "name",
  },
  {
    name: "PasswordResetForm: adres",
    element: () => <PasswordResetForm signInHref="/zaloguj" onSubmit={noop} />,
    selector: 'input[name="username"]',
    autocomplete: "username",
  },
  {
    name: "NewPasswordForm: nowe hasło",
    element: () => <NewPasswordForm onSubmit={noop} />,
    selector: 'input[name="new-password"]',
    autocomplete: "new-password",
  },
];

describe("autocomplete pól ekranów logowania (tabela „Komponenty ekranów logowania i MFA” architektury design)", () => {
  it.each(CASES)("$name", ({ element, selector, autocomplete }) => {
    mount(element());
    expect(q(selector).getAttribute("autocomplete")).toBe(autocomplete);
  });

  it("kod zapasowy ma autocomplete=off", () => {
    mount(
      <MfaChallenge
        methods={["totp", "recovery_code"]}
        onSubmitTotp={noop}
        onSubmitRecoveryCode={noop}
      />,
    );
    click(q("button:not([type=submit])"));
    expect(q('input[name="recovery_code"]').getAttribute("autocomplete")).toBe("off");
  });

  it("pola hasła rejestracji i nowego hasła niosą passwordrules z polityką 12 znaków", () => {
    mount(<RegistrationForm termsHref="/regulamin" onSubmit={noop} />);
    expect(q('input[name="new-password"]').getAttribute("passwordrules")).toBe("minlength: 12;");
  });

  it("pole kodu ma inputmode numeric i 6 cyfr", () => {
    mount(<TotpEnrollment qrCodeSrc={QR} secret="JBSWY3DPEHPK3PXP" onConfirm={noop} />);
    const field = q('input[name="totp"]');
    expect(field.getAttribute("inputmode")).toBe("numeric");
    expect(field.getAttribute("maxlength")).toBe("6");
  });
});

describe("wklejanie nie jest blokowane (WCAG 3.3.8)", () => {
  it.each([
    [
      "hasło logowania",
      <SignInForm key="a" onSubmit={noop} forgotPasswordHref="/o" />,
      'input[name="password"]',
    ],
    [
      "kod z aplikacji",
      <MfaChallenge key="b" methods={["totp"]} onSubmitTotp={noop} onSubmitRecoveryCode={noop} />,
      'input[name="totp"]',
    ],
    [
      "kod potwierdzenia",
      <TotpEnrollment key="c" qrCodeSrc={QR} secret="JBSWY3DPEHPK3PXP" onConfirm={noop} />,
      'input[name="totp"]',
    ],
    ["nowe hasło", <NewPasswordForm key="d" onSubmit={noop} />, 'input[name="new-password"]'],
  ] as const)("zdarzenie paste w polu: %s", (_name, element, selector) => {
    mount(element);
    for (const field of qa(selector)) expect(pasteInto(field).defaultPrevented).toBe(false);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
