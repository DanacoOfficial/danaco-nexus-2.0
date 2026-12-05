// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/auth/passkey-button.tsx
// Responsibility:   Implements passkey-button.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useEffect, useRef, useState } from "react";
import { IconKey } from "@nexus/design-icons/react";
import { type BaseProps } from "../types.ts";
import { Button } from "../components/button.tsx";
import {
  assertionToJson,
  requestOptionsFromJson,
  type PasskeyAssertionJson,
  type PasskeyRequestOptionsJson,
} from "./passkey-codec.ts";

export interface PasskeyError {
  /** `cancelled`: użytkownik zamknął okno przeglądarki; `failed`: błąd pobrania opcji albo klucza. */
  reason: "cancelled" | "failed";
  cause: unknown;
}

export interface PasskeyHandlers {
  /** Pobiera opcje z serwera tożsamości (`…/passkey/options`); wywoływane przy każdej próbie. */
  getOptions: () => Promise<PasskeyRequestOptionsJson>;
  /** Odbiera asercję w JSON; kod Nexus Home wysyła ją na `…/passkey`. */
  onAssertion: (assertion: PasskeyAssertionJson) => void | Promise<void>;
  onError?: (error: PasskeyError) => void;
}

export interface PasskeyButtonProps extends BaseProps, PasskeyHandlers {
  /** Wariant `sign-in` służy do logowania bez hasła, a `second-factor` jest drugim składnikiem po haśle. */
  variant?: "sign-in" | "second-factor";
  label?: string;
  /** Podpowiedź klucza w polu adresu (`autocomplete="… webauthn"`), gdy przeglądarka ją obsługuje. */
  conditional?: boolean;
  disabled?: boolean;
  fullWidth?: boolean;
}

const LABELS = {
  "sign-in": "Zaloguj się kluczem dostępu",
  "second-factor": "Użyj klucza dostępu",
} as const;

const FAILURE_MESSAGE =
  "Nie udało się użyć klucza dostępu. Spróbuj ponownie albo zaloguj się w inny sposób.";

function isCancellation(error: unknown): boolean {
  return error instanceof DOMException && error.name === "NotAllowedError";
}

function isAbort(error: unknown): boolean {
  return error instanceof DOMException && error.name === "AbortError";
}

function webAuthnAvailable(): boolean {
  return typeof window !== "undefined" && "PublicKeyCredential" in window;
}

async function conditionalAvailable(): Promise<boolean> {
  const check = (
    globalThis as {
      PublicKeyCredential?: { isConditionalMediationAvailable?: () => Promise<boolean> };
    }
  ).PublicKeyCredential?.isConditionalMediationAvailable;
  return check ? await check.call(PublicKeyCredential) : false;
}

async function requestAssertion(
  handlers: PasskeyHandlers,
  mediation: CredentialMediationRequirement | undefined,
  signal: AbortSignal,
): Promise<void> {
  const options = await handlers.getOptions();
  const credential = await navigator.credentials.get({
    publicKey: requestOptionsFromJson(options),
    ...(mediation ? { mediation } : {}),
    signal,
  });
  if (signal.aborted || !credential) return;
  await handlers.onAssertion(assertionToJson(credential as PublicKeyCredential));
}

function handleAssertionError(
  cause: unknown,
  aborted: boolean,
  modal: boolean,
  handlers: PasskeyHandlers,
  setFailed: (failed: boolean) => void,
): void {
  if (aborted || isAbort(cause)) return;
  const reason = isCancellation(cause) ? "cancelled" : "failed";
  if (modal && reason === "failed") setFailed(true);
  handlers.onError?.({ reason, cause });
}

interface PasskeyFlow {
  available: boolean;
  busy: boolean;
  failed: boolean;
  start: () => void;
}

/** Hook prowadzi przebieg WebAuthn: żądanie modalne po kliknięciu i opcjonalne żądanie `conditional` od montowania. */
function usePasskeyFlow(handlers: PasskeyHandlers, conditional: boolean): PasskeyFlow {
  const [available, setAvailable] = useState(false);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const pending = useRef<AbortController | null>(null);
  const latest = useRef(handlers);
  latest.current = handlers;

  const run = async (mediation: CredentialMediationRequirement | undefined) => {
    pending.current?.abort();
    const controller = new AbortController();
    pending.current = controller;
    const modal = mediation !== "conditional";
    setBusy(modal);
    if (modal) setFailed(false);
    try {
      await requestAssertion(latest.current, mediation, controller.signal);
    } catch (cause) {
      handleAssertionError(cause, controller.signal.aborted, modal, latest.current, setFailed);
    } finally {
      if (modal && pending.current === controller) setBusy(false);
    }
  };

  useEffect(() => {
    setAvailable(webAuthnAvailable());
  }, []);

  useEffect(() => {
    if (!available || !conditional) return undefined;
    let active = true;
    void conditionalAvailable().then((supported) => {
      if (active && supported) void run("conditional");
    });
    return () => {
      active = false;
      pending.current?.abort();
    };
    // `run` czyta aktualne wywołania zwrotne z `latest`, więc ponowne uruchomienie jest zbędne.
  }, [available, conditional]);

  return {
    available,
    busy,
    failed,
    start: () => {
      void run(undefined);
    },
  };
}

/**
 * Komponent jest przyciskiem logowania kluczem dostępu (WebAuthn). Ukryty, gdy przeglądarka nie ma
 * `window.PublicKeyCredential`. Anulowanie okna przeglądarki nie jest błędem widocznym dla użytkownika.
 */
export function PasskeyButton({
  getOptions,
  onAssertion,
  onError,
  variant = "sign-in",
  label,
  conditional = false,
  disabled = false,
  fullWidth = true,
  ...rest
}: PasskeyButtonProps) {
  const { available, busy, failed, start } = usePasskeyFlow(
    { getOptions, onAssertion, ...(onError ? { onError } : {}) },
    conditional,
  );
  if (!available) return null;
  return (
    <div className="nx-passkey" {...rest}>
      <Button
        variant="secondary"
        size="lg"
        fullWidth={fullWidth}
        iconStart={<IconKey size={16} />}
        loading={busy}
        loadingLabel="Czekam na klucz dostępu"
        disabled={disabled}
        onClick={start}
      >
        {label ?? LABELS[variant]}
      </Button>
      {failed ? (
        <p role="alert" className="nx-auth__error">
          {FAILURE_MESSAGE}
        </p>
      ) : null}
    </div>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
