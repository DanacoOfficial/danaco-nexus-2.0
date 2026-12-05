// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/tests/auth/forms.test.tsx
// Responsibility:   Implements forms.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// @vitest-environment happy-dom
import { describe, expect, it, vi } from "vitest";
import {
  ExternalProviderButtons,
  MfaChallenge,
  NewPasswordForm,
  PasswordResetForm,
  RecoveryCodesList,
  RegistrationForm,
  SignInForm,
  TotpEnrollment,
} from "../../src/auth/index.ts";
import { click, mount, q, qa, typeInto } from "../support/dom.tsx";
import { flush, input, stubWebAuthn, submitForm } from "./support.tsx";

const form = () => q("form", HTMLFormElement);

describe("SignInForm", () => {
  it("nie wysyła pustego formularza i pokazuje błędy przy polach", () => {
    const onSubmit = vi.fn();
    mount(<SignInForm onSubmit={onSubmit} forgotPasswordHref="/odzyskiwanie" />);
    submitForm(form());
    expect(onSubmit).not.toHaveBeenCalled();
    expect(qa('[aria-invalid="true"]')).toHaveLength(2);
    expect(document.body.textContent).toContain("Podaj adres e-mail.");
    expect(document.body.textContent).toContain("Podaj hasło.");
    expect(document.activeElement).toBe(input('input[name="username"]'));
  });

  it("odrzuca adres bez domeny", () => {
    mount(<SignInForm onSubmit={vi.fn()} forgotPasswordHref="/o" />);
    typeInto(input('input[name="username"]'), "anna@");
    typeInto(input('input[name="password"]'), "tajne");
    submitForm(form());
    expect(document.body.textContent).toContain("nazwa@domena.pl");
  });

  it("wysyła adres bez spacji i hasło bez zmian", () => {
    const onSubmit = vi.fn();
    mount(<SignInForm onSubmit={onSubmit} forgotPasswordHref="/o" />);
    typeInto(input('input[name="username"]'), " anna@example.pl ");
    typeInto(input('input[name="password"]'), "  tajne  ");
    submitForm(form());
    expect(onSubmit).toHaveBeenCalledWith({ email: "anna@example.pl", password: "  tajne  " });
  });

  it("pokazuje błąd formularza z serwera jako alert i stan wysyłania", () => {
    const view = mount(
      <SignInForm
        onSubmit={vi.fn()}
        forgotPasswordHref="/o"
        error="Nieprawidłowy adres e-mail lub hasło."
      />,
    );
    expect(q('[role="alert"]').textContent).toContain("Nieprawidłowy adres e-mail lub hasło.");
    view.rerender(<SignInForm onSubmit={vi.fn()} forgotPasswordHref="/o" status="submitting" />);
    expect(q("button[type=submit]").getAttribute("aria-busy")).toBe("true");
    expect(q("button[type=submit]").textContent).toContain("Logowanie");
  });

  it("pokazuje odnośniki i klucz dostępu tylko, gdy są skonfigurowane", async () => {
    stubWebAuthn(() => Promise.resolve(null));
    const view = mount(<SignInForm onSubmit={vi.fn()} forgotPasswordHref="/odzyskiwanie" />);
    expect(q('a[href="/odzyskiwanie"]').textContent).toBe("Nie pamiętasz hasła?");
    expect(qa(".nx-passkey")).toHaveLength(0);
    expect(qa("a").some((link) => link.textContent === "Załóż konto")).toBe(false);
    view.rerender(
      <SignInForm
        onSubmit={vi.fn()}
        forgotPasswordHref="/odzyskiwanie"
        registerHref="/rejestracja"
        passkey={{ getOptions: () => Promise.resolve({ challenge: "AQ" }), onAssertion: vi.fn() }}
      />,
    );
    await flush();
    expect(q('a[href="/rejestracja"]').textContent).toBe("Załóż konto");
    expect(q(".nx-passkey")).toBeTruthy();
  });

  it("błędy pól z serwera mają pierwszeństwo i dostają fokus", () => {
    mount(
      <SignInForm
        onSubmit={vi.fn()}
        forgotPasswordHref="/o"
        fieldErrors={{ password: "Hasło jest za słabe." }}
      />,
    );
    expect(document.activeElement).toBe(input('input[name="password"]'));
  });
});

describe("MfaChallenge", () => {
  const base = { onSubmitTotp: vi.fn(), onSubmitRecoveryCode: vi.fn() };

  it("ustawia fokus na polu kodu i wysyła 6 cyfr", () => {
    const onSubmitTotp = vi.fn();
    mount(<MfaChallenge methods={["totp"]} {...base} onSubmitTotp={onSubmitTotp} />);
    expect(document.activeElement).toBe(input('input[name="totp"]'));
    typeInto(input('input[name="totp"]'), "12");
    submitForm(form());
    expect(onSubmitTotp).not.toHaveBeenCalled();
    expect(document.body.textContent).toContain("Kod składa się z 6 cyfr.");
    typeInto(input('input[name="totp"]'), "123 456");
    expect(input('input[name="totp"]').value).toBe("123456");
    submitForm(form());
    expect(onSubmitTotp).toHaveBeenCalledWith("123456");
  });

  it("przełącza na kod zapasowy i z powrotem, przenosząc fokus", () => {
    const onSubmitRecoveryCode = vi.fn();
    mount(
      <MfaChallenge
        methods={["totp", "recovery_code"]}
        {...base}
        onSubmitRecoveryCode={onSubmitRecoveryCode}
      />,
    );
    click(qa("button").find((button) => button.textContent === "Użyj kodu zapasowego") as Element);
    expect(document.activeElement).toBe(input('input[name="recovery_code"]'));
    submitForm(form());
    expect(document.body.textContent).toContain("Wpisz kod zapasowy.");
    typeInto(input('input[name="recovery_code"]'), "abcd-efgh");
    submitForm(form());
    expect(onSubmitRecoveryCode).toHaveBeenCalledWith("abcd-efgh");
    click(
      qa("button").find(
        (button) => button.textContent === "Użyj aplikacji uwierzytelniającej",
      ) as Element,
    );
    expect(q('input[name="totp"]')).toBeTruthy();
  });

  it("pokazuje błąd serwera przy polu kodu przez aria-describedby", () => {
    mount(<MfaChallenge methods={["totp"]} {...base} error="Kod jest nieprawidłowy lub wygasł." />);
    const field = input('input[name="totp"]');
    expect(field.getAttribute("aria-invalid")).toBe("true");
    const described = field.getAttribute("aria-describedby") ?? "";
    expect(document.getElementById(described)?.textContent).toContain("Kod jest nieprawidłowy");
  });

  it("dla samego klucza dostępu pokazuje błąd na poziomie formularza", async () => {
    stubWebAuthn(() => Promise.resolve(null));
    mount(
      <MfaChallenge
        methods={["passkey"]}
        {...base}
        error="Nie udało się potwierdzić logowania."
        passkey={{ getOptions: () => Promise.resolve({ challenge: "AQ" }), onAssertion: vi.fn() }}
      />,
    );
    await flush();
    expect(q('[role="alert"]').textContent).toContain("Nie udało się potwierdzić logowania.");
    expect(qa('input[name="totp"]')).toHaveLength(0);
    expect(q("button").textContent).toContain("Użyj klucza dostępu");
  });
});

describe("TotpEnrollment", () => {
  const QR = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg'/%3E";

  it("ma obraz z tekstem alternatywnym, sekret w grupach i kopiowanie", async () => {
    const writeText = vi.fn(() => Promise.resolve());
    Object.defineProperty(navigator, "clipboard", { configurable: true, value: { writeText } });
    mount(<TotpEnrollment qrCodeSrc={QR} secret="JBSWY3DPEHPK3PXP" onConfirm={vi.fn()} />);
    expect(q("img").getAttribute("alt")).toBe("Kod QR do aplikacji uwierzytelniającej");
    expect(q("code").textContent).toBe("JBSW Y3DP EHPK 3PXP");
    click(qa("button").find((button) => button.textContent === "Kopiuj") as Element);
    await flush();
    expect(writeText).toHaveBeenCalledWith("JBSWY3DPEHPK3PXP");
    expect(q('[role="status"]').textContent).toBe("Skopiowano klucz.");
  });

  it("zgłasza niepowodzenie kopiowania i potwierdza kod", async () => {
    Object.defineProperty(navigator, "clipboard", {
      configurable: true,
      value: { writeText: () => Promise.reject(new Error("odmowa")) },
    });
    const onConfirm = vi.fn();
    mount(<TotpEnrollment qrCodeSrc={QR} secret="JBSWY3DPEHPK3PXP" onConfirm={onConfirm} />);
    click(qa("button").find((button) => button.textContent === "Kopiuj") as Element);
    await flush();
    expect(q('[role="status"]').textContent).toContain("Nie udało się skopiować");
    submitForm(form());
    expect(onConfirm).not.toHaveBeenCalled();
    typeInto(input('input[name="totp"]'), "654321");
    submitForm(form());
    expect(onConfirm).toHaveBeenCalledWith("654321");
  });
});

describe("RecoveryCodesList", () => {
  const codes = ["aaaa-1111", "bbbb-2222"];

  it("wypisuje kody, kopiuje wszystkie, pobiera i potwierdza", async () => {
    const writeText = vi.fn(() => Promise.resolve());
    Object.defineProperty(navigator, "clipboard", { configurable: true, value: { writeText } });
    const onDownload = vi.fn();
    const onConfirm = vi.fn();
    mount(<RecoveryCodesList codes={codes} onDownload={onDownload} onConfirm={onConfirm} />);
    expect(qa("li code").map((code) => code.textContent)).toEqual(codes);
    const named = (name: string) =>
      qa("button").find((button) => button.textContent === name) as Element;
    click(named("Kopiuj wszystkie"));
    await flush();
    expect(writeText).toHaveBeenCalledWith("aaaa-1111\nbbbb-2222");
    click(named("Pobierz plik"));
    expect(onDownload).toHaveBeenCalledWith(codes);
    click(named("Zapisałem kody"));
    expect(onConfirm).toHaveBeenCalledOnce();
  });

  it("bez onDownload nie pokazuje przycisku pobierania", () => {
    mount(<RecoveryCodesList codes={codes} onConfirm={vi.fn()} />);
    expect(qa("button").some((button) => button.textContent === "Pobierz plik")).toBe(false);
  });
});

describe("RegistrationForm", () => {
  it("wymaga adresu, hasła o długości 12 znaków i zgody na regulamin", () => {
    const onSubmit = vi.fn();
    mount(<RegistrationForm termsHref="/regulamin" onSubmit={onSubmit} />);
    submitForm(form());
    expect(onSubmit).not.toHaveBeenCalled();
    expect(document.body.textContent).toContain("Zaakceptuj regulamin");
    typeInto(input('input[name="email"]'), "anna@example.pl");
    typeInto(input('input[name="new-password"]'), "krotkie");
    submitForm(form());
    expect(document.body.textContent).toContain("co najmniej 12 znaków.");
    expect(document.body.textContent).toContain("Wpisano: 7.");
  });

  it("wysyła dane po spełnieniu warunków, z imieniem tylko na życzenie", () => {
    const onSubmit = vi.fn();
    mount(<RegistrationForm termsHref="/regulamin" withDisplayName onSubmit={onSubmit} />);
    typeInto(input('input[name="name"]'), " Anna Kowalska ");
    typeInto(input('input[name="email"]'), "anna@example.pl");
    typeInto(input('input[name="new-password"]'), "twelve-characters");
    click(q('[role="checkbox"]'));
    submitForm(form());
    expect(onSubmit).toHaveBeenCalledWith({
      email: "anna@example.pl",
      password: "twelve-characters",
      displayName: "Anna Kowalska",
      acceptTerms: true,
    });
    expect(q(".nx-password-meter__fill").hasAttribute("data-complete")).toBe(true);
  });
});

describe("PasswordResetForm i NewPasswordForm", () => {
  it("po wysłaniu pokazuje jednakowy komunikat bez pola adresu", () => {
    const view = mount(<PasswordResetForm signInHref="/zaloguj" onSubmit={vi.fn()} />);
    view.rerender(<PasswordResetForm signInHref="/zaloguj" status="sent" onSubmit={vi.fn()} />);
    expect(q('[role="status"]').textContent).toContain("Jeśli konto o tym adresie istnieje");
    expect(qa("input")).toHaveLength(0);
    expect(q('a[href="/zaloguj"]')).toBeTruthy();
  });

  it("wysyła adres do odzyskiwania hasła po walidacji", () => {
    const onSubmit = vi.fn();
    mount(<PasswordResetForm signInHref="/zaloguj" onSubmit={onSubmit} />);
    submitForm(form());
    expect(onSubmit).not.toHaveBeenCalled();
    typeInto(input('input[name="username"]'), "anna@example.pl");
    submitForm(form());
    expect(onSubmit).toHaveBeenCalledWith({ email: "anna@example.pl" });
  });

  it("NewPasswordForm domyślnie wylogowuje ze wszystkich urządzeń i pilnuje długości", () => {
    const onSubmit = vi.fn();
    mount(<NewPasswordForm onSubmit={onSubmit} />);
    typeInto(input('input[name="new-password"]'), "krotkie");
    submitForm(form());
    expect(onSubmit).not.toHaveBeenCalled();
    typeInto(input('input[name="new-password"]'), "twelve-characters");
    submitForm(form());
    expect(onSubmit).toHaveBeenCalledWith({
      password: "twelve-characters",
      signOutEverywhere: true,
    });
    click(q('[role="checkbox"]'));
    submitForm(form());
    expect(onSubmit).toHaveBeenLastCalledWith({
      password: "twelve-characters",
      signOutEverywhere: false,
    });
  });
});

describe("ExternalProviderButtons", () => {
  it("rysuje odsyłacz do startu przepływu dla każdego dostawcy", () => {
    mount(
      <ExternalProviderButtons
        providers={["google", "microsoft", "apple", "github"]}
        hrefFor={(provider) => `/api/identity/v1/external/${provider}/start`}
      />,
    );
    const links = qa("a", HTMLAnchorElement);
    expect(links.map((link) => link.textContent)).toEqual([
      "Kontynuuj z Google",
      "Kontynuuj z Microsoft",
      "Kontynuuj z Apple",
      "Kontynuuj z GitHub",
    ]);
    expect(links[0]?.getAttribute("href")).toBe("/api/identity/v1/external/google/start");
    expect(qa("svg[aria-hidden='true']")).toHaveLength(4);
  });

  it("w rejestracji używa innej czasownikowej etykiety, a bez dostawców nic nie rysuje", () => {
    const view = mount(
      <ExternalProviderButtons providers={["github"]} intent="signup" hrefFor={() => "/x"} />,
    );
    expect(q("a").textContent).toBe("Załóż konto przez GitHub");
    view.rerender(<ExternalProviderButtons providers={[]} hrefFor={() => "/x"} />);
    expect(qa("ul")).toHaveLength(0);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
