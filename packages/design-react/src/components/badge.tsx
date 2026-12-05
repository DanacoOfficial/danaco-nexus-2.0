// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/badge.tsx
// Responsibility:   Implements badge.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { ReactNode } from "react";
import { IconClose } from "@nexus/design-icons/react";
import { cx, type BaseProps, type IconSlot, type Tone } from "../types.ts";
import { IconButton } from "./button.tsx";
import { Spinner } from "./progress.tsx";

export interface BadgeProps extends BaseProps {
  tone?: Tone;
  icon?: IconSlot;
  dot?: boolean;
  /** Wariant licznika; powyżej 99 pokazuje „99+”. */
  count?: number;
  loading?: boolean;
  children?: ReactNode;
}

const MAX_COUNT = 99;

export function Badge({
  tone = "neutral",
  icon,
  dot = false,
  count,
  loading = false,
  className,
  children,
  ...rest
}: BadgeProps) {
  if (count !== undefined) {
    return (
      <span className={cx("nx-badge", className)} data-count="" {...rest}>
        {count > MAX_COUNT ? `${String(MAX_COUNT)}+` : count}
      </span>
    );
  }
  return (
    <span className={cx("nx-badge", className)} data-tone={tone} {...rest}>
      {loading ? <Spinner /> : icon}
      {dot && !icon && !loading ? <span className="nx-badge__dot" /> : null}
      {children}
    </span>
  );
}

export interface TagProps extends BaseProps {
  label: string;
  icon?: IconSlot;
  /** Pole oznacza filtr lub narzędzie włączone. */
  active?: boolean;
  onClick?: () => void;
  onRemove?: () => void;
  removeLabel?: string;
  disabled?: boolean;
}

/** Komponent jest etykietą interaktywną: filtrem z możliwością usunięcia. */
export function Tag({
  label,
  icon,
  active = false,
  onClick,
  onRemove,
  removeLabel,
  disabled = false,
  className,
  ...rest
}: TagProps) {
  return (
    <span className={cx("nx-tag", className)} data-active={active ? "true" : undefined} {...rest}>
      <button
        type="button"
        className="nx-tag__button nx-focusable"
        onClick={onClick}
        onKeyDown={(event) => {
          if (event.key === "Backspace" && onRemove) onRemove();
        }}
        aria-pressed={onClick ? active : undefined}
        disabled={disabled || undefined}
      >
        {icon}
        {label}
      </button>
      {onRemove ? (
        <IconButton
          icon={<IconClose size={14} />}
          label={removeLabel ?? `Usuń: ${label}`}
          size="sm"
          hideTooltip
          onClick={onRemove}
          disabled={disabled}
        />
      ) : null}
    </span>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
