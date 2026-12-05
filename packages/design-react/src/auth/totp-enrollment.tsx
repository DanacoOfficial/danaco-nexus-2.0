// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/auth/totp-enrollment.tsx
// Responsibility:   Implements totp-enrollment.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useEffect, useRef, useState } from "react";
import { IconCopy } from "@nexus/design-icons/react";
import { type BaseProps } from "../types.ts";
import { Button } from "../components/button.tsx";
import { OneTimeCodeField } from "../components/text-field.tsx";
import { AuthForm, useFocusInvalid } from "./auth-form.tsx";
import { useClipboardCopy } from "./use-clipboard.ts";
import { TOTP_LENGTH, type AuthFormStatus } from "./types.ts";

export interface TotpEnrollmentProps extends BaseProps {
  /** Pole zawiera adres obrazu kodu QR (na przykład `data:image/svg+xml…`) z `otpauth://` zbudowanego przez Nexus
  /** Home. */
  qrCodeSrc: string;
  /** Pole zawiera sekret w zapisie tekstowym (Base32) dla ręcznego wpisania w aplikacji. */
  secret: string;
  status?: AuthFormStatus;
  error?: string;
  headingLevel?: 1 | 2 | 3;
  onConfirm: (code: string) => void;
}

const SECRET_GROUP = 4;

function groupSecret(secret: string): string {
  return secret.replace(new RegExp(`(.{${String(SECRET_GROUP)}})(?=.)`, "g"), "$1 ");
}

const COPY_STATUS = {
  idle: "",
  copied: "Skopiowano klucz.",
  failed: "Nie udało się skopiować. Zaznacz klucz ręcznie.",
} as const;

function SecretBlock({ qrCodeSrc, secret }: { qrCodeSrc: string; secret: string }) {
  const { state, copy } = useClipboardCopy();
  return (
    <div className="nx-totp">
      <img className="nx-totp__qr" src={qrCodeSrc} alt="Kod QR do aplikacji uwierzytelniającej" />
      <div className="nx-totp__secret">
        <span className="nx-totp__secret-label">
          Nie możesz zeskanować kodu? Wpisz klucz ręcznie:
        </span>
        <code className="nx-totp__secret-value">{groupSecret(secret)}</code>
        <Button
          variant="secondary"
          size="sm"
          iconStart={<IconCopy size={16} />}
          onClick={() => {
            void copy(secret);
          }}
        >
          Kopiuj
        </Button>
        <span role="status" className="nx-visually-hidden">
          {COPY_STATUS[state]}
        </span>
      </div>
    </div>
  );
}

/** Komponent jest ekranem konfiguracji aplikacji uwierzytelniającej: kod QR, klucz tekstowy i pole potwierdzenia
/** kodem. */
export function TotpEnrollment(props: TotpEnrollmentProps) {
  const { qrCodeSrc, secret, status = "idle", error, headingLevel = 1, onConfirm } = props;
  const [code, setCode] = useState("");
  const [clientError, setClientError] = useState<string | undefined>(undefined);
  const { formRef, requestFocus } = useFocusInvalid(error);
  const codeInput = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (error) codeInput.current?.select();
  }, [error]);

  const submit = () => {
    if (code.length < TOTP_LENGTH) {
      setClientError(`Kod składa się z ${String(TOTP_LENGTH)} cyfr.`);
      requestFocus();
      return;
    }
    setClientError(undefined);
    onConfirm(code);
  };

  return (
    <AuthForm
      title="Włącz weryfikację dwuetapową"
      description="Zeskanuj kod QR w aplikacji uwierzytelniającej, a następnie wpisz wyświetlony w niej kod."
      headingLevel={headingLevel}
      formRef={formRef}
      onSubmit={submit}
      className={props.className}
      data-testid={props["data-testid"]}
    >
      <SecretBlock qrCodeSrc={qrCodeSrc} secret={secret} />
      <OneTimeCodeField
        ref={codeInput}
        label="Kod z aplikacji"
        name="totp"
        value={code}
        onChange={setCode}
        error={clientError ?? error}
      />
      <Button
        type="submit"
        variant="primary"
        size="lg"
        fullWidth
        loading={status === "submitting"}
        loadingLabel="Sprawdzanie kodu"
      >
        Potwierdź i włącz
      </Button>
    </AuthForm>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
