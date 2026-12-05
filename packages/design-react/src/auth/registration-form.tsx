// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/auth/registration-form.tsx
// Responsibility:   Implements registration-form.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useState, type ReactNode, type RefObject } from "react";
import { type BaseProps } from "../types.ts";
import { Button } from "../components/button.tsx";
import { Checkbox } from "../components/checkbox.tsx";
import { PasswordField, TextField } from "../components/text-field.tsx";
import { AuthForm, AuthLink, useFocusInvalid } from "./auth-form.tsx";
import { emailError, newPasswordError, PASSWORD_MIN_LENGTH, type AuthFormStatus } from "./types.ts";

export interface RegistrationValues {
  email: string;
  password: string;
  displayName?: string;
  acceptTerms: true;
}

export interface RegistrationFormProps extends BaseProps {
  status?: AuthFormStatus;
  error?: string;
  fieldErrors?: { email?: string; password?: string; displayName?: string; terms?: string };
  headingLevel?: 1 | 2 | 3;
  /** Dodaje pole „Imię i nazwisko” (`display_name` w `POST /api/identity/v1/registrations`). */
  withDisplayName?: boolean;
  termsHref: string;
  signInHref?: string;
  /** Miejsce na `ExternalProviderButtons`. */
  providers?: ReactNode;
  onSubmit: (values: RegistrationValues) => void;
}

type Errors = NonNullable<RegistrationFormProps["fieldErrors"]>;

const PASSWORD_RULES = `minlength: ${String(PASSWORD_MIN_LENGTH)};`;

function validate(email: string, password: string, accepted: boolean): Errors {
  const errors: Errors = {};
  const emailProblem = emailError(email);
  if (emailProblem) errors.email = emailProblem;
  const passwordProblem = newPasswordError(password);
  if (passwordProblem) errors.password = passwordProblem;
  if (!accepted) errors.terms = "Zaakceptuj regulamin, aby założyć konto.";
  return errors;
}

interface RegistrationFields {
  formRef: RefObject<HTMLFormElement | null>;
  email: string;
  setEmail: (value: string) => void;
  password: string;
  setPassword: (value: string) => void;
  displayName: string;
  setDisplayName: (value: string) => void;
  accepted: boolean;
  setAccepted: (value: boolean) => void;
  errors: Errors;
  submit: () => void;
}

/** Hook przechowuje stan pól rejestracji i waliduje je po stronie przeglądarki. */
function useRegistrationFields(props: RegistrationFormProps): RegistrationFields {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [accepted, setAccepted] = useState(false);
  const [clientErrors, setClientErrors] = useState<Errors>({});
  const { formRef, requestFocus } = useFocusInvalid(props.fieldErrors);

  const submit = () => {
    const next = validate(email, password, accepted);
    setClientErrors(next);
    if (Object.keys(next).length > 0) {
      requestFocus();
      return;
    }
    const name = displayName.trim();
    props.onSubmit({
      email: email.trim(),
      password,
      acceptTerms: true,
      ...(props.withDisplayName && name ? { displayName: name } : {}),
    });
  };

  return {
    formRef,
    email,
    setEmail,
    password,
    setPassword,
    displayName,
    setDisplayName,
    accepted,
    setAccepted,
    errors: { ...clientErrors, ...props.fieldErrors },
    submit,
  };
}

function PasswordSection({ fields }: { fields: RegistrationFields }) {
  const { password, errors } = fields;
  const share = Math.min(100, (password.length / PASSWORD_MIN_LENGTH) * 100);
  return (
    <>
      <PasswordField
        label="Hasło"
        name="new-password"
        autoComplete="new-password"
        passwordRules={PASSWORD_RULES}
        description={`Co najmniej ${String(PASSWORD_MIN_LENGTH)} znaków. Wpisano: ${String(password.length)}.`}
        value={password}
        onChange={fields.setPassword}
        error={errors.password}
      />
      <div className="nx-password-meter" aria-hidden="true">
        <span
          className="nx-password-meter__fill"
          data-complete={password.length >= PASSWORD_MIN_LENGTH ? "true" : undefined}
          style={{ inlineSize: `${String(share)}%` }}
        />
      </div>
    </>
  );
}

function IdentityFields({
  fields,
  withDisplayName,
}: {
  fields: RegistrationFields;
  withDisplayName: boolean;
}) {
  return (
    <>
      {withDisplayName ? (
        <TextField
          label="Imię i nazwisko"
          name="name"
          autoComplete="name"
          value={fields.displayName}
          onChange={fields.setDisplayName}
          error={fields.errors.displayName}
        />
      ) : null}
      <TextField
        label="Adres e-mail"
        type="email"
        name="email"
        autoComplete="email"
        autoCapitalize="off"
        autoCorrect="off"
        spellCheck={false}
        inputMode="email"
        value={fields.email}
        onChange={fields.setEmail}
        error={fields.errors.email}
      />
    </>
  );
}

function TermsField({ fields, termsHref }: { fields: RegistrationFields; termsHref: string }) {
  return (
    <Checkbox
      checked={fields.accepted}
      onChange={fields.setAccepted}
      label={
        <>
          Akceptuję <AuthLink href={termsHref}>regulamin</AuthLink>
        </>
      }
      error={fields.errors.terms}
    />
  );
}

/** Komponent jest ekranem rejestracji: adres, hasło ze wskaźnikiem długości i zgoda na regulamin. */
export function RegistrationForm(props: RegistrationFormProps) {
  const {
    status = "idle",
    error,
    headingLevel = 1,
    withDisplayName,
    termsHref,
    signInHref,
  } = props;
  const fields = useRegistrationFields(props);
  return (
    <AuthForm
      title="Załóż konto"
      description="Podaj adres e-mail i ustaw hasło. Na adres wyślemy wiadomość z potwierdzeniem."
      headingLevel={headingLevel}
      error={error}
      formRef={fields.formRef}
      onSubmit={fields.submit}
      className={props.className}
      data-testid={props["data-testid"]}
    >
      <IdentityFields fields={fields} withDisplayName={withDisplayName === true} />
      <PasswordSection fields={fields} />
      <TermsField fields={fields} termsHref={termsHref} />
      <Button
        type="submit"
        variant="primary"
        size="lg"
        fullWidth
        loading={status === "submitting"}
        loadingLabel="Zakładanie konta"
      >
        Załóż konto
      </Button>
      {props.providers}
      {signInHref ? (
        <p className="nx-auth__footer">
          Masz już konto? <AuthLink href={signInHref}>Zaloguj się</AuthLink>
        </p>
      ) : null}
    </AuthForm>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
