import { useId, type ButtonHTMLAttributes, type InputHTMLAttributes, type ReactNode } from 'react';
import { flag } from './shared.ts';

export type ButtonVariant = 'primary' | 'secondary' | 'ghost' | 'danger';
export type ButtonSize = 'small' | 'medium' | 'large';

export interface ButtonProps extends Omit<ButtonHTMLAttributes<HTMLButtonElement>, 'className'> {
  readonly variant?: ButtonVariant;
  readonly size?: ButtonSize;
  readonly iconOnly?: boolean;
  /** Etykieta dostępności — wymagana przy `iconOnly`. */
  readonly label?: string;
}

export function Button({
  variant = 'secondary',
  size = 'medium',
  iconOnly,
  label,
  type = 'button',
  children,
  ...rest
}: ButtonProps) {
  return (
    <button
      {...rest}
      className="nx-button nx-control"
      type={type}
      data-variant={variant}
      data-size={size}
      data-icon-only={flag(iconOnly)}
      aria-label={label}
    >
      {children}
    </button>
  );
}

export interface TextFieldProps extends Omit<
  InputHTMLAttributes<HTMLInputElement>,
  'className' | 'id' | 'aria-invalid' | 'aria-describedby'
> {
  readonly label: string;
  readonly hint?: string;
  readonly error?: string;
}

export function TextField({ label, hint, error, type = 'text', ...rest }: TextFieldProps) {
  const id = useId();
  const described = [hint ? `${id}-hint` : '', error ? `${id}-error` : '']
    .filter((part) => part !== '')
    .join(' ');
  return (
    <div className="nx-field nx-control">
      <label className="nx-field__label" htmlFor={id}>
        {label}
      </label>
      <input
        {...rest}
        id={id}
        className="nx-field__input"
        type={type}
        aria-invalid={error ? 'true' : 'false'}
        aria-describedby={described === '' ? undefined : described}
      />
      {hint ? (
        <span id={`${id}-hint`} className="nx-field__hint">
          {hint}
        </span>
      ) : null}
      {error ? (
        <span id={`${id}-error`} className="nx-field__error" role="alert">
          {error}
        </span>
      ) : null}
    </div>
  );
}

interface ToggleProps {
  readonly checked: boolean;
  readonly onChange: (checked: boolean) => void;
  readonly label: ReactNode;
  readonly disabled?: boolean;
}

export function Switch({ checked, onChange, label, disabled = false }: ToggleProps) {
  return (
    <button
      className="nx-switch nx-control"
      type="button"
      role="switch"
      aria-checked={checked ? 'true' : 'false'}
      aria-disabled={disabled ? 'true' : 'false'}
      onClick={() => {
        if (!disabled) onChange(!checked);
      }}
    >
      <span className="nx-switch__track" aria-hidden="true">
        <span className="nx-switch__thumb" />
      </span>
      <span>{label}</span>
    </button>
  );
}

export function Checkbox({ checked, onChange, label, disabled = false }: ToggleProps) {
  return (
    <button
      className="nx-checkbox nx-control"
      type="button"
      role="checkbox"
      aria-checked={checked ? 'true' : 'false'}
      aria-disabled={disabled ? 'true' : 'false'}
      onClick={() => {
        if (!disabled) onChange(!checked);
      }}
    >
      <span className="nx-checkbox__box" aria-hidden="true">
        <svg className="nx-checkbox__mark" viewBox="0 0 12 12" fill="none">
          <path
            d="M2.5 6.5l2.2 2.2L9.5 3.8"
            stroke="currentColor"
            strokeWidth="1.8"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      </span>
      <span>{label}</span>
    </button>
  );
}
