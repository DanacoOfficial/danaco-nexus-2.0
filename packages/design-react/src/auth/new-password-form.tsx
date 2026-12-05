// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/auth/new-password-form.tsx
// Responsibility:   Implements new-password-form.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useState } from "react";
import { type BaseProps } from "../types.ts";
import { Button } from "../components/button.tsx";
import { Checkbox } from "../components/checkbox.tsx";
import { PasswordField } from "../components/text-field.tsx";
import { AuthForm, useFocusInvalid } from "./auth-form.tsx";
import { newPasswordError, PASSWORD_MIN_LENGTH, type AuthFormStatus } from "./types.ts";

export interface NewPasswordValues {
  password: string;
  /** Pole `sign_out_everywhere` w `POST /api/identity/v1/password-resets/complete`. */
  signOutEverywhere: boolean;
}

export interface NewPasswordFormProps extends BaseProps {
  status?: AuthFormStatus;
  /** Błąd formularza, na przykład wygasły odnośnik albo hasło odrzucone przez politykę. */
  error?: string;
  headingLevel?: 1 | 2 | 3;
  onSubmit: (values: NewPasswordValues) => void;
}

const PASSWORD_RULES = `minlength: ${String(PASSWORD_MIN_LENGTH)};`;

/** Komponent jest ekranem ustawiania nowego hasła po odnośniku z wiadomości. */
export function NewPasswordForm(props: NewPasswordFormProps) {
  const { status = "idle", error, headingLevel = 1, onSubmit } = props;
  const [password, setPassword] = useState("");
  const [signOutEverywhere, setSignOutEverywhere] = useState(true);
  const [clientError, setClientError] = useState<string | undefined>(undefined);
  const { formRef, requestFocus } = useFocusInvalid(undefined);

  const submit = () => {
    const problem = newPasswordError(password);
    setClientError(problem);
    if (problem) {
      requestFocus();
      return;
    }
    onSubmit({ password, signOutEverywhere });
  };

  return (
    <AuthForm
      title="Ustaw nowe hasło"
      description="Wybierz hasło, którego nie używasz w innych serwisach."
      headingLevel={headingLevel}
      error={error}
      formRef={formRef}
      onSubmit={submit}
      className={props.className}
      data-testid={props["data-testid"]}
    >
      <PasswordField
        label="Nowe hasło"
        name="new-password"
        autoComplete="new-password"
        passwordRules={PASSWORD_RULES}
        description={`Co najmniej ${String(PASSWORD_MIN_LENGTH)} znaków.`}
        value={password}
        onChange={setPassword}
        error={clientError}
      />
      <Checkbox
        checked={signOutEverywhere}
        onChange={setSignOutEverywhere}
        label="Wyloguj mnie na wszystkich urządzeniach"
        description="Zakończy aktywne sesje i cofnie klucze urządzeń."
      />
      <Button
        type="submit"
        variant="primary"
        size="lg"
        fullWidth
        loading={status === "submitting"}
        loadingLabel="Zapisywanie"
      >
        Zmień hasło
      </Button>
    </AuthForm>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
