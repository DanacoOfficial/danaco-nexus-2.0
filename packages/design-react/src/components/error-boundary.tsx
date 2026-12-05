// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/error-boundary.tsx
// Responsibility:   Implements error-boundary.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { Component, type ErrorInfo, type ReactNode } from "react";
import { EmptyState } from "./empty-state.tsx";

export interface ErrorBoundaryProps {
  children: ReactNode;
  /** Pole zawiera własny widok błędu; domyślnie jest to pusty stan z przyciskiem odświeżenia. */
  fallback?: (error: Error, reset: () => void) => ReactNode;
  /** Zgłoszenie błędu (na przykład do dziennika aplikacji); komponent niczego sam nie wypisuje. */
  onError?: (error: Error, info: ErrorInfo) => void;
}

interface ErrorBoundaryState {
  error: Error | null;
}

/**
 * Ostatnia siatka pod interfejsem: wyjątek podczas rysowania zdejmuje całe drzewo, więc granica
 * zamienia pustą stronę na zdanie i przycisk. Nie zastępuje obsługi błędów w miejscach, gdzie
 * coś może pójść nie tak.
 */
export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  override state: ErrorBoundaryState = { error: null };

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { error };
  }

  override componentDidCatch(error: Error, info: ErrorInfo): void {
    this.props.onError?.(error, info);
  }

  private readonly reset = (): void => {
    this.setState({ error: null });
  };

  override render(): ReactNode {
    const { error } = this.state;
    if (!error) return this.props.children;
    if (this.props.fallback) return this.props.fallback(error, this.reset);
    return (
      <EmptyState
        variant="error"
        headingLevel={2}
        title="Coś się tu zacięło"
        description="Ten fragment strony napotkał błąd, z którego nie umie wyjść sam. Twoje dane są bezpieczne – odśwież widok albo spróbuj jeszcze raz."
        primaryAction={{ label: "Spróbuj ponownie", onSelect: this.reset }}
        secondaryAction={{
          label: "Odśwież stronę",
          onSelect: () => {
            window.location.reload();
          },
        }}
      />
    );
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
