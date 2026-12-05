// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/text-field.tsx
// Responsibility:   Implements text-field.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { forwardRef, useId, useState, type InputHTMLAttributes, type ReactNode } from "react";
import { IconClose, IconEye, IconEyeOff } from "@nexus/design-icons/react";
import { cx, type BaseProps, type IconSlot } from "../types.ts";
import { IconButton } from "./button.tsx";
import { describedBy, Field } from "./field.tsx";

type NativeInputProps = Omit<
  InputHTMLAttributes<HTMLInputElement>,
  "className" | "value" | "onChange" | "size" | "type" | "children"
>;

export interface TextFieldProps extends BaseProps, NativeInputProps {
  label: string;
  value: string;
  onChange: (value: string) => void;
  hideLabel?: boolean;
  description?: string | undefined;
  error?: string | undefined;
  optional?: boolean;
  iconStart?: IconSlot;
  /** Pole zawiera dodatkową kontrolkę po prawej stronie pola (na przykład przycisk „Pokaż hasło”). */
  endAction?: ReactNode;
  clearable?: boolean;
  size?: "sm" | "md" | "lg";
  type?: "text" | "email" | "url" | "tel" | "number" | "search" | "password";
  /** Pole oznacza kod jednorazowy: włącza krój kodu i cyfry tabelaryczne. */
  code?: boolean;
  /** Pole zawiera kod przekazywany do `describedBy` obok opisu i błędu. */
  extraDescribedBy?: string;
}

interface FrameProps {
  size: "sm" | "md" | "lg";
  invalid: boolean;
  readOnly: boolean | undefined;
  disabled: boolean | undefined;
  iconStart: IconSlot;
  trailing: ReactNode;
  children: ReactNode;
}

/** Komponent renderuje powierzchnię pola: obrys, ikonę z lewej i kontrolki z prawej wokół natywnego `<input>`. */
function InputFrame({
  size,
  invalid,
  readOnly,
  disabled,
  iconStart,
  trailing,
  children,
}: FrameProps) {
  return (
    <div
      className="nx-input"
      data-size={size}
      data-invalid={invalid ? "true" : undefined}
      data-readonly={readOnly ? "true" : undefined}
      data-disabled={disabled ? "true" : undefined}
    >
      {iconStart ? <span className="nx-input__icon">{iconStart}</span> : null}
      {children}
      {trailing}
    </div>
  );
}

interface TrailingProps {
  label: string;
  canClear: boolean;
  onClear: () => void;
  endAction: ReactNode;
}

/** Komponent renderuje kontrolki po prawej stronie pola: przycisk czyszczenia i działanie dodatkowe. */
function Trailing({ label, canClear, onClear, endAction }: TrailingProps) {
  return (
    <>
      {canClear ? (
        <span className="nx-input__action">
          <IconButton
            icon={<IconClose size={16} />}
            label={`Wyczyść: ${label}`}
            size="sm"
            onClick={onClear}
          />
        </span>
      ) : null}
      {endAction ? <span className="nx-input__action">{endAction}</span> : null}
    </>
  );
}

type ControlProps = Omit<TextFieldProps, "hideLabel" | "optional" | "className" | "id"> & {
  id: string;
};

const InputControl = forwardRef<HTMLInputElement, ControlProps>(function InputControl(
  {
    label,
    value,
    onChange,
    description,
    error,
    iconStart,
    endAction,
    clearable = false,
    size = "md",
    type = "text",
    code = false,
    extraDescribedBy,
    id,
    readOnly,
    disabled,
    ...rest
  },
  ref,
) {
  const canClear = clearable && value !== "" && !readOnly && !disabled;
  const clear = () => {
    onChange("");
  };
  const trailing = (
    <Trailing label={label} canClear={canClear} onClear={clear} endAction={endAction} />
  );
  return (
    <InputFrame
      size={size}
      invalid={Boolean(error)}
      readOnly={readOnly}
      disabled={disabled}
      iconStart={iconStart}
      trailing={trailing}
    >
      <input
        ref={ref}
        id={id}
        type={type}
        value={value}
        readOnly={readOnly}
        disabled={disabled}
        onChange={(event) => {
          onChange(event.target.value);
        }}
        aria-invalid={error ? true : undefined}
        aria-describedby={describedBy(id, description, error, extraDescribedBy)}
        className="nx-input__control"
        data-code={code ? "" : undefined}
        {...rest}
      />
    </InputFrame>
  );
});

/**
 * Komponent jest polem jednowierszowym. Natywny `<input>` leży w drzewie światła (menedżery haseł),
 * a `autocomplete`, `inputmode` i `enterkeyhint` trafiają bezpośrednio do niego.
 */
export const TextField = forwardRef<HTMLInputElement, TextFieldProps>(function TextField(
  { hideLabel, optional, className, id, ...control },
  ref,
) {
  const generatedId = useId();
  const inputId = id ?? generatedId;
  const { label, description, error } = control;
  return (
    <Field
      id={inputId}
      label={label}
      hideLabel={hideLabel}
      optional={optional}
      description={description}
      error={error}
      className={className}
    >
      <InputControl ref={ref} id={inputId} {...control} />
    </Field>
  );
});

export interface PasswordFieldProps extends Omit<
  TextFieldProps,
  "type" | "clearable" | "endAction" | "code"
> {
  /** Nowe hasło (rejestracja, zmiana) albo obecne (logowanie); steruje podpowiedzią menedżera haseł. */
  autoComplete?: "current-password" | "new-password";
  /** Reguły haseł serwisu w składni atrybutu `passwordrules`; menedżery haseł generują zgodne hasło. */
  passwordRules?: string;
}

/** Komponent jest polem hasła z przyciskiem „Pokaż hasło”. Wklejanie jest dozwolone. */
export const PasswordField = forwardRef<HTMLInputElement, PasswordFieldProps>(
  function PasswordField({ autoComplete = "current-password", passwordRules, ...rest }, ref) {
    const [visible, setVisible] = useState(false);
    const rulesAttribute = passwordRules ? { passwordrules: passwordRules } : {};
    return (
      <TextField
        ref={ref}
        type={visible ? "text" : "password"}
        autoComplete={autoComplete}
        autoCapitalize="off"
        autoCorrect="off"
        spellCheck={false}
        {...rulesAttribute}
        endAction={
          <IconButton
            icon={visible ? <IconEyeOff size={16} /> : <IconEye size={16} />}
            label={visible ? "Ukryj hasło" : "Pokaż hasło"}
            pressed={visible}
            size="sm"
            onClick={() => {
              setVisible((current) => !current);
            }}
          />
        }
        {...rest}
      />
    );
  },
);

export interface OneTimeCodeFieldProps extends Omit<
  TextFieldProps,
  "type" | "clearable" | "endAction" | "code" | "maxLength" | "inputMode"
> {
  /** Pole zawiera liczbę cyfr kodu. */
  length?: number;
}

const NON_DIGITS = /\D/g;

/** Komponent jest polem kodu jednorazowego: przyjmuje same cyfry, ma podpowiedź `one-time-code` i akceptuje wklejanie
/** kodu ze spacjami. */
export const OneTimeCodeField = forwardRef<HTMLInputElement, OneTimeCodeFieldProps>(
  function OneTimeCodeField({ length = 6, onChange, className, ...rest }, ref) {
    return (
      <TextField
        ref={ref}
        type="text"
        code
        inputMode="numeric"
        autoComplete="one-time-code"
        enterKeyHint="done"
        maxLength={length}
        pattern={`[0-9]{${String(length)}}`}
        spellCheck={false}
        className={cx("nx-one-time-code", className)}
        onChange={(value) => {
          onChange(value.replace(NON_DIGITS, "").slice(0, length));
        }}
        {...rest}
      />
    );
  },
);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
