// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/auth/mfa-challenge.tsx
// Responsibility:   Implements mfa-challenge.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useEffect, useRef, useState, type RefObject } from "react";
import { type BaseProps } from "../types.ts";
import { Button } from "../components/button.tsx";
import { OneTimeCodeField, TextField } from "../components/text-field.tsx";
import { AuthForm, useFocusInvalid } from "./auth-form.tsx";
import { PasskeyButton, type PasskeyHandlers } from "./passkey-button.tsx";
import { TOTP_LENGTH, type AuthFormStatus } from "./types.ts";

/** Typ wylicza metody z odpowiedzi `{"next":"mfa","methods":[…]}` interfejsu logowania. */
export type MfaMethod = "totp" | "recovery_code" | "passkey";

export interface MfaChallengeProps extends BaseProps {
  methods: readonly MfaMethod[];
  status?: AuthFormStatus;
  error?: string;
  headingLevel?: 1 | 2 | 3;
  onSubmitTotp: (code: string) => void;
  onSubmitRecoveryCode: (code: string) => void;
  /** Klucz dostępu jako drugi składnik; używany tylko, gdy `methods` zawiera `passkey`. */
  passkey?: PasskeyHandlers;
}

type CodeView = "totp" | "recovery_code";

function initialView(methods: readonly MfaMethod[]): CodeView | null {
  if (methods.includes("totp")) return "totp";
  return methods.includes("recovery_code") ? "recovery_code" : null;
}

const DESCRIPTIONS: Record<CodeView | "passkey", string> = {
  totp: "Wpisz sześciocyfrowy kod z aplikacji uwierzytelniającej.",
  recovery_code:
    "Wpisz jeden z kodów zapasowych zapisanych przy włączaniu weryfikacji dwuetapowej.",
  passkey: "Potwierdź logowanie kluczem dostępu zapisanym na tym urządzeniu.",
};

interface MfaForm {
  view: CodeView | null;
  code: string;
  setCode: (value: string) => void;
  fieldError: string | undefined;
  codeInput: RefObject<HTMLInputElement | null>;
  formRef: RefObject<HTMLFormElement | null>;
  switchTo: (next: CodeView) => void;
  submit: () => void;
}

/** Hook przechowuje stan formularza drugiego składnika: aktywny widok, wpisany kod, walidację i fokus. */
function useMfaForm(props: MfaChallengeProps): MfaForm {
  const { methods, error, onSubmitTotp, onSubmitRecoveryCode } = props;
  const [view, setView] = useState<CodeView | null>(initialView(methods));
  const [code, setCode] = useState("");
  const [clientError, setClientError] = useState<string | undefined>(undefined);
  const codeInput = useRef<HTMLInputElement>(null);
  const { formRef, requestFocus } = useFocusInvalid(error);

  useEffect(() => {
    codeInput.current?.focus();
  }, [view]);

  const submit = () => {
    const value = code.trim();
    const required = view === "totp" ? TOTP_LENGTH : 1;
    if (value.length < required) {
      setClientError(
        view === "totp" ? `Kod składa się z ${String(TOTP_LENGTH)} cyfr.` : "Wpisz kod zapasowy.",
      );
      requestFocus();
      return;
    }
    setClientError(undefined);
    if (view === "totp") onSubmitTotp(value);
    else onSubmitRecoveryCode(value);
  };

  return {
    view,
    code,
    setCode,
    fieldError: clientError ?? error,
    codeInput,
    formRef,
    switchTo: (next) => {
      setView(next);
      setCode("");
      setClientError(undefined);
    },
    submit,
  };
}

function CodeField({ form }: { form: MfaForm }) {
  if (form.view === "totp") {
    return (
      <OneTimeCodeField
        ref={form.codeInput}
        label="Kod z aplikacji"
        name="totp"
        length={TOTP_LENGTH}
        value={form.code}
        onChange={form.setCode}
        error={form.fieldError}
      />
    );
  }
  if (form.view === "recovery_code") {
    return (
      <TextField
        ref={form.codeInput}
        label="Kod zapasowy"
        name="recovery_code"
        autoComplete="off"
        autoCapitalize="off"
        autoCorrect="off"
        spellCheck={false}
        value={form.code}
        onChange={form.setCode}
        error={form.fieldError}
      />
    );
  }
  return null;
}

interface AlternativesProps {
  form: MfaForm;
  methods: readonly MfaMethod[];
  passkey: PasskeyHandlers | undefined;
}

function Alternatives({ form, methods, passkey }: AlternativesProps) {
  const { view, switchTo } = form;
  return (
    <div className="nx-auth__alternatives">
      {view === "totp" && methods.includes("recovery_code") ? (
        <Button
          variant="ghost"
          fullWidth
          onClick={() => {
            switchTo("recovery_code");
          }}
        >
          Użyj kodu zapasowego
        </Button>
      ) : null}
      {view === "recovery_code" && methods.includes("totp") ? (
        <Button
          variant="ghost"
          fullWidth
          onClick={() => {
            switchTo("totp");
          }}
        >
          Użyj aplikacji uwierzytelniającej
        </Button>
      ) : null}
      {passkey && methods.includes("passkey") ? (
        <PasskeyButton variant="second-factor" {...passkey} />
      ) : null}
    </div>
  );
}

/** Komponent obsługuje drugi składnik logowania: kod z aplikacji, kod zapasowy albo klucz dostępu. */
export function MfaChallenge(props: MfaChallengeProps) {
  const { methods, status = "idle", error, headingLevel = 1, passkey } = props;
  const form = useMfaForm(props);
  return (
    <AuthForm
      title="Potwierdź logowanie"
      description={DESCRIPTIONS[form.view ?? "passkey"]}
      headingLevel={headingLevel}
      error={form.view === null ? error : undefined}
      formRef={form.formRef}
      onSubmit={form.submit}
      className={props.className}
      data-testid={props["data-testid"]}
    >
      <CodeField form={form} />
      {form.view ? (
        <Button
          type="submit"
          variant="primary"
          size="lg"
          fullWidth
          loading={status === "submitting"}
          loadingLabel="Sprawdzanie kodu"
        >
          Potwierdź
        </Button>
      ) : null}
      <Alternatives form={form} methods={methods} passkey={passkey} />
    </AuthForm>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
