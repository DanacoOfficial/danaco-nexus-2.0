// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/auth/password-reset-form.tsx
// Responsibility:   Implements password-reset-form.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useState } from "react";
import { IconMail } from "@nexus/design-icons/react";
import { type BaseProps } from "../types.ts";
import { Button } from "../components/button.tsx";
import { TextField } from "../components/text-field.tsx";
import { AuthForm, AuthLink, useFocusInvalid } from "./auth-form.tsx";
import { emailError } from "./types.ts";

export interface PasswordResetFormProps extends BaseProps {
  /** `sent`: ten sam komunikat niezależnie od tego, czy konto istnieje. */
  status?: "idle" | "submitting" | "sent";
  /** Błąd techniczny wysyłki (na przykład brak połączenia); nie ujawnia istnienia konta. */
  error?: string;
  headingLevel?: 1 | 2 | 3;
  signInHref: string;
  onSubmit: (values: { email: string }) => void;
}

const INTRO = "Podaj adres e-mail konta. Wyślemy odnośnik do ustawienia nowego hasła.";

const SENT_MESSAGE =
  "Jeśli konto o tym adresie istnieje, wysłaliśmy na nie wiadomość z odnośnikiem do ustawienia nowego hasła. Odnośnik jest ważny przez ograniczony czas.";

function ResetFields({
  email,
  onEmailChange,
  error,
  submitting,
}: {
  email: string;
  onEmailChange: (value: string) => void;
  error: string | undefined;
  submitting: boolean;
}) {
  return (
    <>
      <TextField
        label="Adres e-mail"
        type="email"
        name="username"
        autoComplete="username"
        autoCapitalize="off"
        autoCorrect="off"
        spellCheck={false}
        inputMode="email"
        value={email}
        onChange={onEmailChange}
        error={error}
      />
      <Button
        type="submit"
        variant="primary"
        size="lg"
        fullWidth
        loading={submitting}
        loadingLabel="Wysyłanie"
      >
        Wyślij odnośnik
      </Button>
    </>
  );
}

/** Komponent jest ekranem odzyskiwania hasła: pyta o adres e-mail i po wysłaniu pokazuje jednakowy komunikat. */
export function PasswordResetForm(props: PasswordResetFormProps) {
  const { status = "idle", error, headingLevel = 1, signInHref, onSubmit } = props;
  const [email, setEmail] = useState("");
  const [clientError, setClientError] = useState<string | undefined>(undefined);
  const { formRef, requestFocus } = useFocusInvalid(undefined);

  const submit = () => {
    const problem = emailError(email);
    setClientError(problem);
    if (problem) {
      requestFocus();
      return;
    }
    onSubmit({ email: email.trim() });
  };

  return (
    <AuthForm
      title="Odzyskiwanie hasła"
      description={status === "sent" ? undefined : INTRO}
      headingLevel={headingLevel}
      error={error}
      formRef={formRef}
      onSubmit={submit}
      className={props.className}
      data-testid={props["data-testid"]}
    >
      {status === "sent" ? (
        <p role="status" className="nx-auth__notice">
          <IconMail size={16} />
          <span>{SENT_MESSAGE}</span>
        </p>
      ) : (
        <ResetFields
          email={email}
          onEmailChange={setEmail}
          error={clientError}
          submitting={status === "submitting"}
        />
      )}
      <p className="nx-auth__footer">
        <AuthLink href={signInHref}>Wróć do logowania</AuthLink>
      </p>
    </AuthForm>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
