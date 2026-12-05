// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/textarea.tsx
// Responsibility:   Implements textarea.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import {
  forwardRef,
  useId,
  type CSSProperties,
  type KeyboardEvent,
  type TextareaHTMLAttributes,
} from "react";
import type { BaseProps } from "../types.ts";
import { describedBy, Field } from "./field.tsx";

type NativeTextareaProps = Omit<
  TextareaHTMLAttributes<HTMLTextAreaElement>,
  "className" | "value" | "onChange" | "rows" | "children"
>;

export interface TextareaProps extends BaseProps, NativeTextareaProps {
  label: string;
  value: string;
  onChange: (value: string) => void;
  hideLabel?: boolean;
  description?: string;
  error?: string;
  optional?: boolean;
  minRows?: number;
  maxRows?: number;
  maxLength?: number;
  /** Funkcja jest wywoływana przez Ctrl+Enter albo ⌘+Enter. */
  onSubmit?: () => void;
}

const WARNING_SHARE = 0.9;

interface CounterProps {
  id: string;
  length: number;
  max: number;
  level: "danger" | "warning" | undefined;
}

function rowLimits(min: number, max: number): CSSProperties {
  return { "--nx-textarea-min-rows": min, "--nx-textarea-max-rows": max } as CSSProperties;
}

function submitOnCtrlEnter(event: KeyboardEvent, onSubmit: (() => void) | undefined): void {
  if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) onSubmit?.();
}

/** Funkcja zwraca poziom ostrzeżenia licznika i komunikat po przekroczeniu limitu. */
function counterState(length: number, max: number | undefined, error: string | undefined) {
  const overflow = max === undefined ? 0 : Math.max(0, length - max);
  const level: CounterProps["level"] =
    overflow > 0
      ? "danger"
      : max !== undefined && length / max >= WARNING_SHARE
        ? "warning"
        : undefined;
  return { level, message: overflow > 0 ? `Skróć tekst o ${String(overflow)} znaków.` : error };
}

/** Licznik znaków; od 90% limitu ogłasza zmiany czytnikom ekranu. */
function CharacterCounter({ id, length, max, level }: CounterProps) {
  return (
    <span
      id={id}
      className="nx-field__counter"
      data-level={level}
      aria-live={length / max >= WARNING_SHARE ? "polite" : "off"}
    >
      {length} / {max}
    </span>
  );
}

export const Textarea = forwardRef<HTMLTextAreaElement, TextareaProps>(function Textarea(
  {
    label,
    value,
    onChange,
    hideLabel,
    description,
    error,
    optional,
    minRows = 3,
    maxRows = 10,
    maxLength,
    onSubmit,
    id,
    className,
    ...rest
  },
  ref,
) {
  const generatedId = useId();
  const textareaId = id ?? generatedId;
  const { level, message } = counterState(value.length, maxLength, error);
  const counterId = `${textareaId}-counter`;
  const extra = maxLength === undefined ? undefined : counterId;
  const counter = extra && maxLength !== undefined && (
    <CharacterCounter id={counterId} length={value.length} max={maxLength} level={level} />
  );

  return (
    <Field
      id={textareaId}
      label={label}
      hideLabel={hideLabel}
      optional={optional}
      description={description}
      error={message}
      labelAside={counter || null}
      className={className}
    >
      <textarea
        ref={ref}
        id={textareaId}
        className="nx-textarea"
        value={value}
        rows={minRows}
        style={rowLimits(minRows, maxRows)}
        onChange={(event) => {
          onChange(event.target.value);
        }}
        onKeyDown={(event) => {
          submitOnCtrlEnter(event, onSubmit);
        }}
        aria-invalid={message ? true : undefined}
        aria-describedby={describedBy(textareaId, description, message, extra)}
        {...rest}
      />
    </Field>
  );
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
