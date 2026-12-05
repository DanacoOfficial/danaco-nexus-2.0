// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/auth/auth-form.tsx
// Responsibility:   Implements auth-form.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import {
  useEffect,
  useId,
  useRef,
  useState,
  type SyntheticEvent,
  type ReactNode,
  type RefObject,
} from "react";
import { IconStatusError } from "@nexus/design-icons/react";
import { cx, type BaseProps } from "../types.ts";

export interface FocusInvalid {
  formRef: RefObject<HTMLFormElement | null>;
  /** Przenosi fokus na pierwsze pole oznaczone `aria-invalid` po następnym wyrenderowaniu. */
  requestFocus: () => void;
}

/** Fokus na pierwszym błędnym polu po nieudanej próbie wysłania albo po nowych błędach z serwera. */
export function useFocusInvalid(serverSignal: unknown): FocusInvalid {
  const formRef = useRef<HTMLFormElement>(null);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    if (attempt === 0 && !serverSignal) return;
    formRef.current?.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus();
  }, [attempt, serverSignal]);
  return {
    formRef,
    requestFocus: () => {
      setAttempt((current) => current + 1);
    },
  };
}

export interface AuthFormProps extends BaseProps {
  title: string;
  description?: string | undefined;
  headingLevel?: 1 | 2 | 3;
  /** Błąd całego formularza, na przykład „Nieprawidłowy adres lub hasło”; ogłaszany czytnikom ekranu. */
  error?: string | undefined;
  formRef?: RefObject<HTMLFormElement | null>;
  onSubmit: () => void;
  children: ReactNode;
}

/** Wspólna oprawa ekranów logowania: nagłówek, opis, błąd formularza i treść. */
export function AuthForm({
  title,
  description,
  headingLevel = 1,
  error,
  formRef,
  onSubmit,
  className,
  children,
  ...rest
}: AuthFormProps) {
  const headingId = useId();
  const Heading = `h${String(headingLevel)}` as "h1" | "h2" | "h3";
  const submit = (event: SyntheticEvent<HTMLFormElement>) => {
    event.preventDefault();
    onSubmit();
  };
  return (
    <form
      ref={formRef}
      className={cx("nx-auth", className)}
      aria-labelledby={headingId}
      noValidate
      onSubmit={submit}
      {...rest}
    >
      <header className="nx-auth__header">
        <Heading id={headingId} className="nx-auth__title">
          {title}
        </Heading>
        {description ? <p className="nx-auth__description">{description}</p> : null}
      </header>
      {error ? (
        <p role="alert" className="nx-auth__error">
          <IconStatusError size={16} />
          <span>{error}</span>
        </p>
      ) : null}
      {children}
    </form>
  );
}

/** Odsyłacz w ekranach logowania. */
export function AuthLink({ href, children }: { href: string; children: ReactNode }) {
  return (
    <a className="nx-auth__link nx-focusable" href={href}>
      {children}
    </a>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
