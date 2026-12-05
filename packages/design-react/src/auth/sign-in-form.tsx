// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/auth/sign-in-form.tsx
// Responsibility:   Implements sign-in-form.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useState, type ReactNode } from "react";
import { type BaseProps } from "../types.ts";
import { Button } from "../components/button.tsx";
import { PasswordField, TextField } from "../components/text-field.tsx";
import { AuthForm, AuthLink, useFocusInvalid } from "./auth-form.tsx";
import { PasskeyButton, type PasskeyHandlers } from "./passkey-button.tsx";
import { emailError, type AuthFormStatus } from "./types.ts";

export interface SignInValues {
  email: string;
  password: string;
}

type SignInErrors = { email?: string; password?: string };

export interface SignInFormProps extends BaseProps {
  status?: AuthFormStatus;
  /** Błąd formularza, na przykład „Nieprawidłowy adres e-mail lub hasło.”; nie wskazuje, które pole jest błędne. */
  error?: string;
  fieldErrors?: SignInErrors;
  initialEmail?: string;
  headingLevel?: 1 | 2 | 3;
  onSubmit: (values: SignInValues) => void;
  forgotPasswordHref: string;
  registerHref?: string;
  /** Logowanie kluczem dostępu; bez tej właściwości przycisk się nie pojawia. */
  passkey?: PasskeyHandlers & { conditional?: boolean };
  /** Miejsce na `ExternalProviderButtons`. */
  providers?: ReactNode;
}

/** Hook przechowuje stan pól logowania i waliduje je po stronie przeglądarki. */
function useSignInFields(props: SignInFormProps) {
  const [email, setEmail] = useState(props.initialEmail ?? "");
  const [password, setPassword] = useState("");
  const [clientErrors, setClientErrors] = useState<SignInErrors>({});
  const { formRef, requestFocus } = useFocusInvalid(props.fieldErrors);

  const submit = () => {
    const next: SignInErrors = {};
    const emailProblem = emailError(email);
    if (emailProblem) next.email = emailProblem;
    if (password === "") next.password = "Podaj hasło.";
    setClientErrors(next);
    if (next.email || next.password) {
      requestFocus();
      return;
    }
    props.onSubmit({ email: email.trim(), password });
  };

  return {
    formRef,
    submit,
    email,
    setEmail,
    password,
    setPassword,
    emailMessage: props.fieldErrors?.email ?? clientErrors.email,
    passwordMessage: props.fieldErrors?.password ?? clientErrors.password,
  };
}

/** Komponent pokazuje klucz dostępu, dostawców zewnętrznych i odnośnik do rejestracji pod przyciskiem logowania. */
function SignInExtras({ passkey, providers, registerHref }: SignInFormProps) {
  return (
    <>
      {passkey ? (
        <>
          <p className="nx-auth__divider">lub</p>
          <PasskeyButton variant="sign-in" {...passkey} />
        </>
      ) : null}
      {providers}
      {registerHref ? (
        <p className="nx-auth__footer">
          Nie masz konta? <AuthLink href={registerHref}>Załóż konto</AuthLink>
        </p>
      ) : null}
    </>
  );
}

/** Komponent jest ekranem logowania: adres, hasło, klucz dostępu i odnośniki do odzyskiwania hasła oraz rejestracji. */
export function SignInForm(props: SignInFormProps) {
  const { status = "idle", error, headingLevel = 1, forgotPasswordHref } = props;
  const fields = useSignInFields(props);
  return (
    <AuthForm
      title="Zaloguj się"
      description="Użyj adresu e-mail i hasła do konta Nexus."
      headingLevel={headingLevel}
      error={error}
      formRef={fields.formRef}
      onSubmit={fields.submit}
      className={props.className}
      data-testid={props["data-testid"]}
    >
      <TextField
        label="Adres e-mail"
        type="email"
        name="username"
        autoComplete="username webauthn"
        autoCapitalize="off"
        autoCorrect="off"
        spellCheck={false}
        inputMode="email"
        value={fields.email}
        onChange={fields.setEmail}
        error={fields.emailMessage}
      />
      <PasswordField
        label="Hasło"
        name="password"
        autoComplete="current-password"
        value={fields.password}
        onChange={fields.setPassword}
        error={fields.passwordMessage}
      />
      <div className="nx-auth__links">
        <AuthLink href={forgotPasswordHref}>Nie pamiętasz hasła?</AuthLink>
      </div>
      <Button
        type="submit"
        variant="primary"
        size="lg"
        fullWidth
        loading={status === "submitting"}
        loadingLabel="Logowanie"
      >
        Zaloguj się
      </Button>
      <SignInExtras {...props} />
    </AuthForm>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
