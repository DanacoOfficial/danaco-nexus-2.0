// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/empty-state.tsx
// Responsibility:   Implements empty-state.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { IconAiSparkle, IconFolder, IconSearch, IconStatusError } from "@nexus/design-icons/react";
import { cx, type BaseProps, type IconSlot } from "../types.ts";
import { Button } from "./button.tsx";

export type EmptyStateVariant = "empty" | "no-results" | "error" | "first-run";

export interface EmptyStateAction {
  label: string;
  icon?: IconSlot;
  onSelect: () => void;
}

export interface EmptyStateProps extends BaseProps {
  variant?: EmptyStateVariant;
  icon?: IconSlot;
  title: string;
  description?: string;
  /** Pole zawiera poziom nagłówka dopasowany do widoku. */
  headingLevel?: 2 | 3 | 4;
  primaryAction?: EmptyStateAction;
  secondaryAction?: EmptyStateAction;
  /** Pole opisuje działanie asystenta i używa wariantu `ai` przycisku. */
  aiAction?: EmptyStateAction;
}

const DEFAULT_ICON: Record<EmptyStateVariant, IconSlot> = {
  empty: <IconFolder size={24} />,
  "no-results": <IconSearch size={24} />,
  error: <IconStatusError size={24} />,
  "first-run": <IconAiSparkle size={24} />,
};

type ActionsProps = Record<
  "primaryAction" | "secondaryAction" | "aiAction",
  EmptyStateAction | undefined
>;

function EmptyStateActions({ primaryAction, secondaryAction, aiAction }: ActionsProps) {
  return (
    <div className="nx-empty-state__actions">
      {primaryAction ? (
        <Button variant="primary" iconStart={primaryAction.icon} onClick={primaryAction.onSelect}>
          {primaryAction.label}
        </Button>
      ) : null}
      {secondaryAction ? (
        <Button
          variant="secondary"
          iconStart={secondaryAction.icon}
          onClick={secondaryAction.onSelect}
        >
          {secondaryAction.label}
        </Button>
      ) : null}
      {aiAction ? (
        <Button
          variant="ai"
          iconStart={aiAction.icon ?? <IconAiSparkle size={16} />}
          onClick={aiAction.onSelect}
        >
          {aiAction.label}
        </Button>
      ) : null}
    </div>
  );
}

/** Komponent pokazuje pusty stan zawsze z następnym krokiem. */
export function EmptyState({
  variant = "empty",
  icon,
  title,
  description,
  headingLevel = 3,
  primaryAction,
  secondaryAction,
  aiAction,
  className,
  ...rest
}: EmptyStateProps) {
  const Heading = `h${String(headingLevel)}` as "h2" | "h3" | "h4";
  return (
    <div
      className={cx("nx-empty-state", className)}
      data-variant={variant}
      role={variant === "error" ? "alert" : undefined}
      {...rest}
    >
      <span className="nx-empty-state__icon">{icon ?? DEFAULT_ICON[variant]}</span>
      <Heading className="nx-empty-state__title">{title}</Heading>
      {description ? <p className="nx-empty-state__description">{description}</p> : null}
      {(primaryAction ?? secondaryAction ?? aiAction) ? (
        <EmptyStateActions
          primaryAction={primaryAction}
          secondaryAction={secondaryAction}
          aiAction={aiAction}
        />
      ) : null}
    </div>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
