// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/react/extension-result.tsx
// Responsibility:   Implements extension-result.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useEffect, useState } from "react";
import { IconButton, Spinner } from "@nexus/design-react";
import { IconClose } from "@nexus/design-icons/react";
import { openResultStream, pl, type ResultSourceFactory, type ResultState } from "../core/index.ts";

export interface ExtensionResultPanelProps {
  /** Adres strumienia SSE z odpowiedzi 202; `null` pokazuje stan niepowodzenia. */
  eventsUrl: string | null;
  title?: string;
  /** Pole zawiera poziom nagłówka (`aria-level`); domyślnie wynosi 2. */
  headingLevel?: number;
  onClose?: () => void;
  /** Fabryka źródła zdarzeń; w testach zastępuje `EventSource`. */
  sourceFactory?: ResultSourceFactory;
}

const FAILED: ResultState = { status: "failed", text: "" };

/** Panel wyników działania punktu rozszerzenia: tekst napływa strumieniem SSE. */
export function ExtensionResultPanel({
  eventsUrl,
  title = pl.extension.resultTitle,
  headingLevel = 2,
  onClose,
  sourceFactory,
}: ExtensionResultPanelProps) {
  const [state, setState] = useState<ResultState>({ status: "running", text: "" });
  useEffect(() => {
    if (eventsUrl === null) {
      setState(FAILED);
      return;
    }
    setState({ status: "running", text: "" });
    return openResultStream(eventsUrl, setState, sourceFactory);
  }, [eventsUrl, sourceFactory]);
  const status =
    state.status === "running"
      ? pl.extension.resultRunning
      : state.status === "done"
        ? pl.extension.resultDone
        : pl.extension.resultFailed;
  return (
    <section className="nx-extension-result" aria-label={title} data-status={state.status}>
      <div className="nx-extension-result__header">
        <div className="nx-extension-result__title" role="heading" aria-level={headingLevel}>
          {title}
        </div>
        {onClose === undefined ? null : (
          <IconButton
            size="sm"
            icon={<IconClose size={18} />}
            label={pl.extension.resultClose}
            onClick={onClose}
          />
        )}
      </div>
      <div aria-live="polite">
        {state.status === "running" ? (
          <p className="nx-extension-result__text">
            <Spinner /> {status}
          </p>
        ) : null}
        {state.status === "failed" ? <p className="nx-extension-result__text">{status}</p> : null}
        {state.text === "" ? null : <p className="nx-extension-result__text">{state.text}</p>}
      </div>
    </section>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
