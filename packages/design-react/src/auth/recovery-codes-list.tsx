// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/auth/recovery-codes-list.tsx
// Responsibility:   Implements recovery-codes-list.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useId } from "react";
import { IconCopy, IconDownload } from "@nexus/design-icons/react";
import { cx, type BaseProps } from "../types.ts";
import { Button } from "../components/button.tsx";
import { useClipboardCopy } from "./use-clipboard.ts";

export interface RecoveryCodesListProps extends BaseProps {
  codes: readonly string[];
  /** Zapis pliku robi Nexus Home; bez tej właściwości przycisk „Pobierz plik” się nie pojawia. */
  onDownload?: (codes: readonly string[]) => void;
  onConfirm: () => void;
  headingLevel?: 1 | 2 | 3;
}

const COPY_STATUS = {
  idle: "",
  copied: "Skopiowano wszystkie kody.",
  failed: "Nie udało się skopiować kodów. Zaznacz je ręcznie.",
} as const;

/** Komponent pokazuje listę kodów zapasowych z kopiowaniem, pobraniem i potwierdzeniem zapisania. */
export function RecoveryCodesList({
  codes,
  onDownload,
  onConfirm,
  headingLevel = 1,
  className,
  ...rest
}: RecoveryCodesListProps) {
  const { state, copy } = useClipboardCopy();
  const titleId = useId();
  const Heading = `h${String(headingLevel)}` as "h1" | "h2" | "h3";
  return (
    <section className={cx("nx-auth", className)} aria-labelledby={titleId} {...rest}>
      <header className="nx-auth__header">
        <Heading id={titleId} className="nx-auth__title">
          Kody zapasowe
        </Heading>
        <p className="nx-auth__description">
          Każdy kod można użyć tylko raz. Zapisz je w bezpiecznym miejscu: bez nich nie odzyskasz
          dostępu do konta po utracie urządzenia z aplikacją uwierzytelniającą.
        </p>
      </header>
      <ul className="nx-recovery-codes" aria-label="Kody zapasowe">
        {codes.map((code) => (
          <li key={code}>
            <code>{code}</code>
          </li>
        ))}
      </ul>
      <div className="nx-auth__actions">
        <Button
          variant="secondary"
          iconStart={<IconCopy size={16} />}
          onClick={() => {
            void copy(codes.join("\n"));
          }}
        >
          Kopiuj wszystkie
        </Button>
        {onDownload ? (
          <Button
            variant="secondary"
            iconStart={<IconDownload size={16} />}
            onClick={() => {
              onDownload(codes);
            }}
          >
            Pobierz plik
          </Button>
        ) : null}
      </div>
      <span role="status" className="nx-visually-hidden">
        {COPY_STATUS[state]}
      </span>
      <Button variant="primary" size="lg" fullWidth onClick={onConfirm}>
        Zapisałem kody
      </Button>
    </section>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
